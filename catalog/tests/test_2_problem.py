"""문제 2 골드 회원 금액 — 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤 통과해야 한다.

번호(C1 · G1 · G2)는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class ProblemTests(TestCase):
    def setUp(self):
        # 호두 깜빠뉴 정가 4,350원: 골드 회원가 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원
        self.walnut = make_product("호두 깜빠뉴", make_category("빵", "bread"), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_member_price(self):
        # Given: 골드 회원, 호두 깜빠뉴(4,350원) 2개
        # When: 상세 → 장바구니 → 주문을 따라간다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가(3,910원), 장바구니 합계 = 주문 금액(7,820원)
        self.assertEqual(seen["detail"], "3,910원")
        self.assertEqual(seen["cart_unit"], seen["detail"], "장바구니 단가가 상세 회원가와 다르다")
        self.assertEqual(seen["cart_total"], seen["order_total"], "장바구니 합계가 주문 금액과 다르다")
        self.assertEqual(seen["order_total"], "7,820원")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_setting_change_reaches_all_five_screens(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다(4,350 × 85 ÷ 100 = 3,697.5 → 3,690원)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 회원이 2개를 담아 주문한다
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳이 모두 15% 값(3,690원 · 「골드 회원 15% 할인」)을 보인다
        for screen, (follows, shown) in report.items():
            with self.subTest(화면=screen):
                self.assertTrue(follows, f"{screen}이(가) 설정을 따르지 않는다: {shown}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting_without_hardcoding(self):
        # Given: 앱 코드(catalog/ · templates/)
        # When: 설정 접근과 할인 숫자 · 문구를 찾는다
        report = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(report["setting_reads"]), 1, f"설정 참조: {report['setting_reads']}")
        self.assertEqual(report["literals"], [], f"하드코딩: {report['literals']}")
