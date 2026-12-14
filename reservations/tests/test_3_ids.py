"""문제 3 — 기능 · 테스트 ID 검사. notes/FEATURE_MAP.md와 테스트 주석의 ID가 어긋나지 않는지 본다.

화면을 열지 않는다(파일만 읽는다). 공통 로직은 catalog/tests/ids.py에 있다.
이 검사는 문제 3의 도메인(PICKUP) 행의 주석을 본다.
"""

from django.test import SimpleTestCase

from catalog.tests.ids import check_comments, check_format, load_map

DOMAINS = {"PICKUP"}


class IdTests(SimpleTestCase):
    def assertNoProblems(self, problems):
        self.assertEqual(problems, [], f"ID 문제 {len(problems)}건:\n  " + "\n  ".join(problems))

    # 기능 · 테스트 ID의 형식과 중복, 매핑의 테스트 이름
    def test_ids_format_and_uniqueness(self):
        self.assertNoProblems(check_format(load_map()))

    # 매핑과 테스트 바로 위 주석의 ID가 어긋나지 않는다
    def test_ids_map_matches_test_comments(self):
        self.assertNoProblems(check_comments(load_map(), DOMAINS))
