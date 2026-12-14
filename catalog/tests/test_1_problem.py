"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤 통과해야 한다.

사용자가 느끼는 「느림」을 쿼리 수로 옮긴 기준이다. 번호는 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products

MAX_QUERIES = 8


class ProblemTests(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        cache.clear()
        category = make_category("대량", "bulk", display_order=1)
        make_products(5, category=category)
        small = self.count_queries()
        make_products(20, category=category)  # 모두 25개
        large = self.count_queries()

        self.assertEqual(
            large,
            small,
            f"상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가). 상품이 늘어도 같아야 한다",
        )
        self.assertLessEqual(large, MAX_QUERIES, f"상품 25개 → 쿼리 {large}개 ({MAX_QUERIES}개 이하여야 한다)")
