"""문제 2 — 기능 · 테스트 ID 검사. notes/FEATURE_MAP.md와 테스트 주석의 ID가 어긋나지 않는지 본다.

화면을 열지 않는다(파일만 읽는다). 이 검사는 문제 2의 도메인(PRICING · COMMON) 행의 주석을 본다.
"""

import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from catalog.tests.ids import check_comments, check_format, load_map

DOMAINS = {"PRICING", "COMMON"}

BAD_MAP = """| 기능 ID | 기능 | 코드 | 테스트 | 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 정상 행 | `a.py:f` | T-PRICING-001-FUNC-001 → test_not_a_real_test | P1 |
| F-PRICING-001 | 기능 ID가 겹친다 | `a.py:f` | | P2 |
| F-PRCING-002 | 도메인 철자가 틀리다 | `a.py:f` | | P3 |
| F-PRICING-003 | 테스트 ID의 번호가 기능과 다르다 | `a.py:f` | T-PRICING-009-FUNC-001 → test_ids_format_and_uniqueness | P4 |
| F-PRICING-004 | 테스트 칸이 비어 있다(건너뛴다) | `a.py:f` | | P5 |
"""


class IdTests(SimpleTestCase):
    def assertNoProblems(self, problems):
        self.assertEqual(problems, [], f"ID 문제 {len(problems)}건:\n  " + "\n  ".join(problems))

    # 기능 · 테스트 ID의 형식과 중복, 매핑의 테스트 이름
    def test_ids_format_and_uniqueness(self):
        self.assertNoProblems(check_format(load_map()))

    # 매핑과 테스트 바로 위 주석의 ID가 어긋나지 않는다
    def test_ids_map_matches_test_comments(self):
        self.assertNoProblems(check_comments(load_map(), DOMAINS))

    # ID 검사기가 틀린 매핑을 실제로 잡는다(일부러 틀린 매핑을 임시 파일로 만들어 먹인다)
    def test_ids_checker_detects_bad_map(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "BAD_MAP.md"
            bad.write_text(BAD_MAP, encoding="utf-8")
            problems = "\n".join(check_format(load_map(bad)))
        self.assertIn("test_not_a_real_test이(가) 테스트 파일에 없다", problems, "없는 테스트 이름을 잡지 못했다")
        self.assertIn("기능 ID가 3줄과 겹친다", problems, "겹친 기능 ID를 잡지 못했다")
        self.assertIn("F-PRCING-002: 기능 ID 형식이 틀리다", problems, "틀린 도메인을 잡지 못했다")
        self.assertIn("도메인 · 번호가 기능 ID와 다르다", problems, "기능과 어긋난 테스트 ID를 잡지 못했다")
        self.assertNotIn("F-PRICING-004", problems, "테스트 칸이 빈 행은 건너뛰어야 한다")
