"""문제 2 골드 회원 금액 — 회귀 테스트. 고치기 전에도 고친 뒤에도 통과해야 한다.

번호(P1~P4)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다. 맞다고 볼 금액은 docs/rules-2.md로 계산한 값이다(화면 값을 베끼지 않는다).
장바구니 단가가 상세 회원가와 같은지는 재현 테스트(C1)가 본다. 여기서는 지금 틀린 그 한 곳(골드 장바구니 단가 4,350원 상품)을 정답으로 적지 않는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pages import read_rows
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


def won(text):
    return int(text.replace(",", "").replace("원", ""))


def format_won(amount):
    return f"{amount:,}원"


def order_with_lines(client, tier, lines):
    """등급을 고르고 [(상품, 수량), ...]을 담아 주문한다 → (장바구니 화면 HTML, 주문 완료 화면 HTML)."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for product, quantity in lines:
        client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
    cart = client.get("/cart/").content.decode("utf-8")
    order_page = client.post("/order/", follow=True).content.decode("utf-8")
    return cart, order_page


class PricingFeatureTests(TestCase):
    def setUp(self):
        self.category = make_category("빵", "bread")

    def product(self, price, name="회원가 상품"):
        return make_product(name, self.category, price=price)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_everywhere(self):
        # 정답 데이터셋: 4,350원 일반 → 4,350원 / 같은 상품 골드 → 3,910원
        for tier, want in [("basic", "4,350원"), ("gold", "3,910원")]:
            with self.subTest(등급=tier):
                # Given: 정가 4,350원 상품
                product = self.product(4350)
                # When: 그 등급의 회원이 목록 · 상세 · 주문 화면을 따라간다
                seen = screen_prices(self.client, product.slug, quantity=1, tier=tier)
                # Then: 일반은 모든 화면에서 정가, 골드는 회원가이고 일반에는 배너가 없다
                self.assertEqual(seen["list"], want)
                self.assertEqual(seen["detail"], want)
                self.assertEqual(seen["order_unit"], want)
                if tier == "basic":
                    self.assertEqual(seen["cart_unit"], want)
                    self.assertEqual(seen["banner"], "")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_basic_quantity_three_amounts_and_no_banner(self):
        # 정답 데이터셋: 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
        # Given: 정가 2,995원 상품
        product = self.product(2995)
        # When: 일반 등급 회원이 3개를 담아 주문한다
        seen = screen_prices(self.client, product.slug, quantity=3, tier="basic")
        # Then: 장바구니 · 주문 모두 정가 단가와 줄 금액, 배너 없음
        self.assertEqual(seen["list"], "2,995원")
        self.assertEqual(seen["detail"], "2,995원")
        self.assertEqual(seen["cart_unit"], "2,995원")
        self.assertEqual(seen["cart_line"], "8,985원")
        self.assertEqual(seen["cart_total"], "8,985원")
        self.assertEqual(seen["order_unit"], "2,995원")
        self.assertEqual(seen["order_total"], "8,985원")
        self.assertEqual(seen["banner"], "")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_ten_won(self):
        # 정답 데이터셋 한 줄 = subTest 한 행(2,990원은 업무 규칙 P2의 예시)
        for price, want in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(정가=price):
                # Given: 정가 price인 상품
                product = self.product(price)
                # When: 골드 회원이 화면을 따라간다
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문의 회원가
                self.assertEqual(seen["list"], want)
                self.assertEqual(seen["detail"], want)
                self.assertEqual(seen["order_unit"], want)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    def test_p2_cart_unit_for_prices_without_half_up_tail(self):
        # 장바구니 단가: 끝자리 반올림이 갈리지 않는 정가(5,000 → 4,500 · 2,990 → 2,691 → 2,690). 갈리는 4,350원은 재현 테스트 C1이 본다.
        for price, want in [(5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(정가=price):
                # Given: 정가 price인 상품
                product = self.product(price)
                # When: 골드 회원이 1개를 장바구니에 담는다
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then: 장바구니 단가
                self.assertEqual(seen["cart_unit"], want)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_is_unit_times_quantity(self):
        # 정답 데이터셋: 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원
        # Given: 회원가가 3,910원이 되는 상품(정가 4,350원)
        product = self.product(4350)
        # When: 골드 회원이 2개를 담아 주문한다
        cart, order_page = order_with_lines(self.client, "gold", [(product, 2)])
        # Then: 주문 완료 화면의 줄 금액 · 주문 금액, 장바구니는 자기 단가 × 수량
        order_row = next(r for r in _rows(order_page, "data-line") if r["slug"] == product.slug)
        self.assertEqual(order_row["unit_price"], "3,910원")
        self.assertEqual(order_row["line_total"], "7,820원")
        self.assertEqual(_text(order_page, "order-total"), "7,820원")
        cart_row = next(r for r in _rows(cart, "data-line") if r["slug"] == product.slug)
        self.assertEqual(won(cart_row["line_total"]), won(cart_row["unit_price"]) * 2)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_total_is_sum_of_lines(self):
        # 정답 데이터셋: 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원
        # Given: 회원가 3,910원(정가 4,350원) 상품과 4,500원(정가 5,000원) 상품
        a, b = self.product(4350, "상품 A"), self.product(5000, "상품 B")
        # When: 골드 회원이 A 2개, B 1개를 담아 주문한다
        cart, order_page = order_with_lines(self.client, "gold", [(a, 2), (b, 1)])
        # Then: 주문 완료의 줄 금액과 주문 금액
        rows = {r["slug"]: r for r in _rows(order_page, "data-line")}
        self.assertEqual(rows[a.slug]["line_total"], "7,820원")
        self.assertEqual(rows[b.slug]["line_total"], "4,500원")
        self.assertEqual(_text(order_page, "order-total"), "12,320원")
        # Then: 장바구니 합계는 장바구니에 보이는 줄 금액의 합
        cart_lines = [won(r["line_total"]) for r in _rows(cart, "data-line")]
        self.assertEqual(won(_text(cart, "cart-total")), sum(cart_lines))

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        # 정답 데이터셋: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」 (일반 등급은 배너 없음)
        for tier, want in [("gold", "골드 회원 10% 할인"), ("basic", "")]:
            with self.subTest(등급=tier):
                # Given: 할인율 10%(운영 설정 그대로), 상품 하나
                product = self.product(4350)
                set_tier(self.client, tier)
                # When: 상세 · 목록 화면을 연다
                detail = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
                listing = self.client.get("/products/").content.decode("utf-8")
                # Then: 머리글 배너 문구
                self.assertEqual(_text(detail, "member-banner"), want)
                self.assertEqual(_text(listing, "member-banner"), want)

    # 기능: (새 기능) 상품 목록의 골드 회원가 칸에 회원가가 보인다 · F-PRICING-008 · T-PRICING-008-FUNC-001
    def test_p2_list_column_shows_member_price_for_gold_only(self):
        # Given: 정가 4,350원 상품
        product = self.product(4350)
        for tier, want_member, want_price in [("gold", "3,910원", "4,350원"), ("basic", None, "4,350원")]:
            with self.subTest(등급=tier):
                # When: 그 등급의 회원이 목록을 연다
                set_tier(self.client, tier)
                row = next(r for r in read_rows(self.client.get("/products/").content) if r["slug"] == product.slug)
                # Then: 골드는 회원가 칸, 일반은 회원가 칸 없이 정가
                self.assertEqual(row.get("member_price"), want_member)
                self.assertEqual(row["price"], want_price)

    # 기능: (새 기능) 주문 완료 화면에 저장된 줄 단가 · 줄 금액 · 주문 금액이 보인다 · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_p3_order_complete_shows_saved_amounts(self):
        # Given: 정가 4,350원 상품 · 5,000원 상품(골드 회원가 3,910원 · 4,500원)
        a, b = self.product(4350, "상품 A"), self.product(5000, "상품 B")
        # When: 골드 회원이 주문한 뒤, 주문 완료 화면을 다시 연다(저장된 값을 보여 주는지)
        set_tier(self.client, "gold")
        self.client.post("/cart/clear/")
        self.client.post(f"/cart/add/{a.slug}/", {"quantity": 2})
        self.client.post(f"/cart/add/{b.slug}/", {"quantity": 1})
        placed = self.client.post("/order/", follow=True)
        again = self.client.get(placed.redirect_chain[-1][0]).content.decode("utf-8")
        # Then: 줄 단가 · 줄 금액 · 주문 금액
        rows = {r["slug"]: r for r in _rows(again, "data-line")}
        self.assertEqual((rows[a.slug]["unit_price"], rows[a.slug]["line_total"]), ("3,910원", "7,820원"))
        self.assertEqual((rows[b.slug]["unit_price"], rows[b.slug]["line_total"]), ("4,500원", "4,500원"))
        self.assertEqual(_text(again, "order-total"), "12,320원")
