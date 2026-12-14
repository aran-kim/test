"""기능 · 테스트 ID 검사의 공통 로직 (notes/FEATURE_MAP.md ↔ 테스트 주석).

ID 규칙은 CLAUDE.md 「이름 규칙」의 「ID 규칙」이다.
    기능 ID  F-{DOMAIN}-{NNN}           테스트 ID  T-{DOMAIN}-{NNN}-{TYPE}-{NNN}

test_2_ids.py · test_3_ids.py가 아래 함수를 불러 쓴다. 이 파일은 FEATURE_MAP.md와 테스트 파일을 읽기만 한다.

    from catalog.tests.ids import load_map, check_format, check_comments
    rows = load_map()
    problems = check_format(rows) + check_comments(rows, domains={"PRICING"})   # 빈 목록이면 통과

검사하는 것
    check_format    ID 형식 · 중복 · 테스트 ID가 자기 기능과 맞는가 · 매핑의 테스트 이름이 실제 테스트 파일에 있는가
    check_comments  매핑과 테스트 바로 위 주석의 ID가 어긋나지 않는가(양쪽 방향)
테스트 칸이 빈 행(테스트 전 기능)은 건너뛴다.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # app 폴더
MAP_FILE = ROOT / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [ROOT / "catalog" / "tests", ROOT / "reservations" / "tests"]

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FEATURE_ID = re.compile(rf"F-({'|'.join(DOMAINS)})-(\d{{3}})")
TEST_ID = re.compile(rf"T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})")
ANY_FEATURE_ID = re.compile(r"\bF-[A-Z]+-\d+\b")  # 형식이 틀린 ID도 찾아서 알리려고
ANY_TEST_ID = re.compile(r"\bT-[A-Z]+-\d+(?:-[A-Z]+-\d+)?\b")
TEST_ENTRY = re.compile(r"^\s*(T-[A-Za-z0-9-]+)\s*(?:→|->)\s*(test_\w+)\s*$")
DEF_LINE = re.compile(r"^\s*def (test_\w+)\(")


def load_map(path=MAP_FILE):
    """매핑 표의 기능 행 목록. 행마다 {id, feature, code, tests: [(테스트 ID, 이름)], numbers, line}."""
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        if not line.lstrip().startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        cells += [""] * (5 - len(cells))
        tests = []
        for entry in re.split(r"<br\s*/?>", cells[3]):
            entry = entry.strip()
            if not entry or entry in ("-", "—"):
                continue
            match = TEST_ENTRY.match(entry)
            tests.append(match.groups() if match else (entry, None))  # 형식이 틀린 칸도 담아서 check_format이 알린다
        rows.append({"id": cells[0], "feature": cells[1], "code": cells[2], "tests": tests, "numbers": cells[4], "line": number})
    return rows


def index_test_comments():
    """{테스트 이름: [(파일 이름, 바로 위 주석 한 줄 또는 None)]} — 테스트 파일에서 읽는다."""
    found = {}
    for folder in TEST_DIRS:
        for file in sorted(folder.glob("test_*.py")):
            lines = file.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines):
                match = DEF_LINE.match(line)
                if not match:
                    continue
                j = i - 1
                while j >= 0 and lines[j].lstrip().startswith("@"):  # 데코레이터는 건너뛴다
                    j -= 1
                comment = lines[j].strip() if j >= 0 and lines[j].lstrip().startswith("#") else None
                found.setdefault(match.group(1), []).append((file.name, comment))
    return found


def check_format(rows):
    """ID 형식 · 중복 · 기능과 테스트 ID의 짝 · 매핑의 테스트 이름이 실제 있는가. 문제가 있으면 문장 목록."""
    problems = []
    seen_features, seen_tests = {}, {}
    known_names = index_test_comments()
    for row in rows:
        where = f"매핑 {row['line']}줄 {row['id']}"
        feature = FEATURE_ID.fullmatch(row["id"])
        if not feature:
            problems.append(f"{where}: 기능 ID 형식이 틀리다(F-{{DOMAIN}}-{{NNN}}, DOMAIN은 {' · '.join(DOMAINS)})")
        if row["id"] in seen_features:
            problems.append(f"{where}: 기능 ID가 {seen_features[row['id']]}줄과 겹친다")
        seen_features.setdefault(row["id"], row["line"])
        for test_id, name in row["tests"]:
            test = TEST_ID.fullmatch(test_id)
            if not test:
                problems.append(f"{where}: 테스트 ID 「{test_id}」 형식이 틀리다(T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}}, TYPE은 {' · '.join(TYPES)}) 또는 「ID → 이름」 꼴이 아니다")
                continue
            if feature and (test.group(1), test.group(2)) != (feature.group(1), feature.group(2)):
                problems.append(f"{where}: 테스트 ID {test_id}의 도메인 · 번호가 기능 ID와 다르다")
            if test_id in seen_tests:
                problems.append(f"{where}: 테스트 ID {test_id}가 {seen_tests[test_id]}줄과 겹친다")
            seen_tests.setdefault(test_id, row["line"])
            if name not in known_names:
                problems.append(f"{where}: 테스트 이름 {name}이(가) 테스트 파일에 없다")
    return problems


def check_comments(rows, domains):
    """매핑과 테스트 주석이 어긋나는 곳. domains의 행은 주석에 기능 ID · 테스트 ID가 있어야 하고(테스트 칸이 빈 행은 건너뜀),
    주석에 ID가 있는 테스트는 어느 도메인이든 매핑에 같은 짝으로 있어야 한다."""
    problems = []
    comments = index_test_comments()
    mapped = {}  # 테스트 ID → (이름, 기능 ID)
    for row in rows:
        for test_id, name in row["tests"]:
            if name:
                mapped[test_id] = (name, row["id"])

    # 매핑 → 주석: 이 문제 도메인의 행만 본다(문제 1의 테스트는 베이스라인 뒤라 주석에 ID가 없다)
    for row in rows:
        match = FEATURE_ID.fullmatch(row["id"])
        if not match or match.group(1) not in domains:
            continue
        for test_id, name in row["tests"]:
            for file_name, comment in comments.get(name, []):
                where = f"{file_name}의 {name}"
                if not comment:
                    problems.append(f"{where}: 바로 위에 주석이 없다(매핑은 {row['id']} · {test_id})")
                    continue
                if row["id"] not in comment:
                    problems.append(f"{where}: 주석에 기능 ID {row['id']}이(가) 없다")
                if test_id not in comment:
                    problems.append(f"{where}: 주석에 테스트 ID {test_id}이(가) 없다")

    # 주석 → 매핑: 주석에 ID를 단 테스트는 매핑에 같은 짝으로 있어야 한다
    for name, places in comments.items():
        for file_name, comment in places:
            if not comment:
                continue
            for found in ANY_TEST_ID.findall(comment):
                where = f"{file_name}의 {name}"
                if found not in mapped:
                    problems.append(f"{where}: 주석의 테스트 ID {found}이(가) 매핑에 없다")
                elif mapped[found][0] != name:
                    problems.append(f"{where}: 주석의 테스트 ID {found}이(가) 매핑에서는 다른 테스트({mapped[found][0]})다")
            for found in ANY_FEATURE_ID.findall(comment):
                if found not in {row["id"] for row in rows}:
                    problems.append(f"{file_name}의 {name}: 주석의 기능 ID {found}이(가) 매핑에 없다")
    return problems
