"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전에도 고친 뒤에도 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면에 보이는 글자(표 · 문구)로 확인하고,
쿼리 모양이나 함수 이름은 보지 않는다. 번호는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.core.cache import cache
from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ListTestCase(TestCase):
    def setUp(self):
        cache.clear()  # 화면을 저장해 두는 코드가 있어도 다른 테스트의 결과가 섞이지 않게

    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드가 {response.status_code}이다(200이어야 한다)")
        return read_rows(response.content)

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = DETAIL_RATING.search(html)
        return " ".join(found.group(1).split()) if found else None


class FeatureTests(ListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        for name in ["가 롤", "나 롤", "다 롤"]:
            make_product(name, cake)
        make_product("라 롤(판매 중지)", cake, is_active=False)

        rows = self.rows()

        self.assertEqual(names(rows), ["가 롤", "나 롤", "다 롤"], f"판매 중 3개 + 판매 중지 1개 → 화면 {len(rows)}줄 {names(rows)} (3줄이어야 한다)")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_sorted_by_category_order_then_name(self):
        # 일부러 종류 순서와 반대로, 이름 순서와 반대로 만든다
        bread = make_category("식빵", "bread", 2)
        etc = make_category("기타빵", "etc", 3)
        cake = make_category("케이크", "cake", 1)
        make_product("가나 빵", etc)  # 이름은 가장 앞이지만 종류 순서가 마지막이다
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)

        rows = self.rows()

        self.assertEqual(
            names(rows), ["녹차 롤", "호두 롤", "우유 식빵", "가나 빵"], f"화면 순서 {names(rows)} (녹차 롤, 호두 롤, 우유 식빵, 가나 빵이어야 한다)"
        )

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_max_three_then_rest(self):
        cake = make_category("케이크", "cake", 1)
        # 재료를 가나다순이 아닌 순서로 넣는다(넣은 순서대로 보이면 틀린다)
        make_product("재료 5개", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("재료 4개", cake, ingredients=["호두", "우유", "버터", "밀가루"])
        make_product("재료 3개", cake, ingredients=["호두", "버터", "밀가루"])

        shown = {name: row["ingredients"] for name, row in by_name(self.rows()).items()}

        self.assertEqual(shown["재료 5개"], "달걀, 밀가루, 버터 외 2개", f"재료 5개 → 「{shown['재료 5개']}」")
        self.assertEqual(shown["재료 4개"], "밀가루, 버터, 우유 외 1개", f"재료 4개 → 「{shown['재료 4개']}」 (3개까지 보이고 외 1개)")
        self.assertEqual(shown["재료 3개"], "밀가루, 버터, 호두", f"재료 3개 → 「{shown['재료 3개']}」 (「외」가 붙으면 안 된다)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_sums_open_stores_only(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰가 여럿 있어도 재고 합계는 그대로여야 한다(재고와 리뷰를 한 번에 묶다가 부풀리는 실수)
        make_product("재고 합산", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, 4])

        shown = by_name(self.rows())["재고 합산"]["stock"]

        self.assertEqual(shown, "7개", f"본점 3 + 강남점 4 + 수원점(휴업) 10 → 「{shown}」 (7개이어야 한다)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_boundary(self):
        cake = make_category("케이크", "cake", 1)
        open_store, closed = make_store("본점"), make_store("수원점", is_open=False)
        make_product("영업 0 휴업 5", cake, stocks=[(open_store, 0), (closed, 5)])
        make_product("영업 1 휴업 5", cake, stocks=[(open_store, 1), (closed, 5)])
        make_product("재고 행 없음", cake)

        rows = by_name(self.rows())

        self.assertEqual(rows["영업 0 휴업 5"]["stock"], "품절", f"영업 매장 0 + 휴업 5 → 「{rows['영업 0 휴업 5']['stock']}」 (품절이어야 한다)")
        self.assertEqual(rows["영업 1 휴업 5"]["stock"], "1개", f"영업 매장 1 + 휴업 5 → 「{rows['영업 1 휴업 5']['stock']}」 (1개이어야 한다)")
        self.assertEqual(rows["재고 행 없음"]["stock"], "품절", f"재고 없음 → 「{rows['재고 행 없음']['stock']}」 (품절이어야 한다)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("별점 4.25", cake, reviews=[4, 4, 5, 4, (1, True)])  # 보이는 4개 평균 4.25
        make_product("별점 4.24", cake, reviews=[4] * 19 + [5] * 6)  # 106 / 25 = 4.24
        make_product("리뷰 없음", cake)
        make_product("숨김만", cake, reviews=[(5, True)])

        shown = {name: row["rating"] for name, row in by_name(self.rows()).items()}

        self.assertEqual(shown["별점 4.25"], "4.3 (4)", f"보이는 4, 4, 5, 4 + 숨김 1 (평균 4.25) → 「{shown['별점 4.25']}」 (4.3 (4)이어야 한다)")
        self.assertEqual(shown["별점 4.24"], "4.2 (25)", f"평균 4.24(리뷰 25개) → 「{shown['별점 4.24']}」 (4.2 (25)이어야 한다)")
        self.assertEqual(shown["리뷰 없음"], "리뷰 없음", f"리뷰 0개 → 「{shown['리뷰 없음']}」")
        self.assertEqual(shown["숨김만"], "리뷰 없음", f"숨김 리뷰 1개뿐 → 「{shown['숨김만']}」 (리뷰 없음이어야 한다)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("링크 상품", cake, slug="cake-001")

        row = by_name(self.rows())["링크 상품"]

        self.assertEqual(row["href"], "/products/cake-001/", f"slug cake-001 → 링크 {row['href']} (/products/cake-001/이어야 한다)")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200, f"링크 {row['href']} 응답 코드 {detail.status_code}")
        self.assertContains(detail, "링크 상품")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])

        before = by_name(self.rows())["재고 변경"]["stock"]
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        after = by_name(self.rows())["재고 변경"]["stock"]

        self.assertEqual(before, "7개", f"본점 3 + 강남점 4 → 「{before}」")
        self.assertEqual(after, "12개", f"본점 3 → 8으로 바꾼 뒤 새로 고침 → 「{after}」 (12개이어야 한다 — 예전 값 {before}이 남아 있다)")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰 변경", cake, reviews=[4, 4])

        first = by_name(self.rows())["리뷰 변경"]["rating"]
        added = Review.objects.create(product=product, rating=5)
        second = by_name(self.rows())["리뷰 변경"]["rating"]
        Review.objects.filter(pk=added.pk).update(is_hidden=True)
        third = by_name(self.rows())["리뷰 변경"]["rating"]

        self.assertEqual(first, "4.0 (2)", f"리뷰 4, 4 → 「{first}」")
        self.assertEqual(second, "4.3 (3)", f"리뷰 5 추가(평균 4.33) → 「{second}」 (4.3 (3)이어야 한다)")
        self.assertEqual(third, "4.0 (2)", f"추가한 리뷰를 숨김 → 「{third}」 (4.0 (2)이어야 한다)")

    # 상품 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_c1_category_column_shows_category_name(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("딸기 케이크", cake)
        make_product("우유 식빵", bread)

        rows = by_name(self.rows())

        self.assertEqual(rows["딸기 케이크"]["category"], "케이크", f"딸기 케이크의 종류 칸 → 「{rows['딸기 케이크']['category']}」")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵", f"우유 식빵의 종류 칸 → 「{rows['우유 식빵']['category']}」")

    # 종류를 고르면 그 종류의 판매 중인 상품만 보이고, 종류 이름 옆 숫자는 판매 중인 상품 수다
    def test_c2_category_filter_shows_only_that_category(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("가 케이크", cake)
        make_product("나 케이크", cake)
        make_product("다 케이크(중지)", cake, is_active=False)
        make_product("우유 식빵", bread)

        cake_response = self.client.get("/products/?category=cake")
        cake_names = names(read_rows(cake_response.content))
        bread_names = names(self.rows("/products/?category=bread"))

        self.assertEqual(cake_names, ["가 케이크", "나 케이크"], f"?category=cake → {cake_names} (판매 중인 케이크 2개이어야 한다)")
        self.assertEqual(bread_names, ["우유 식빵"], f"?category=bread → {bread_names}")
        self.assertContains(cake_response, "케이크 (2)")  # 판매 중지는 세지 않는다
        self.assertContains(cake_response, "식빵 (1)")
        self.assertEqual(self.client.get("/products/?category=none").status_code, 404, "없는 종류는 404이어야 한다")

    # 상품 상세의 리뷰 제목 옆에 숨김 리뷰를 뺀 평균 별점과 리뷰 수가 보이고, 없으면 「리뷰 없음」이다
    def test_d1_detail_rating_matches_rule(self):
        cake = make_category("케이크", "cake", 1)
        rated = make_product("상세 별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        none = make_product("상세 리뷰 없음", cake)
        hidden_only = make_product("상세 숨김만", cake, reviews=[(5, True)])

        self.assertEqual(self.detail_rating(rated), "4.3 (4)", f"상세: 보이는 4, 4, 5, 4 + 숨김 1 → 「{self.detail_rating(rated)}」 (4.3 (4)이어야 한다)")
        self.assertEqual(self.detail_rating(none), "리뷰 없음", f"상세: 리뷰 0개 → 「{self.detail_rating(none)}」")
        self.assertEqual(self.detail_rating(hidden_only), "리뷰 없음", f"상세: 숨김 리뷰 1개뿐 → 「{self.detail_rating(hidden_only)}」")
