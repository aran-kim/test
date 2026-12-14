# 문제 3 픽업 예약 — 원인 분석 (코드는 고치지 않았다)

근거: `docs/request-3.md` · `docs/rules-3.md` · `notes/problems.md` · `harness/CONTRACT-3.md` 「문제 기록」과 직접 열어 본 코드.
작성: 문제 3 담당 서브에이전트(`analyze-cause` 절차). 메인 대화가 핵심 줄을 다시 열어 확인했다(`reservations/views.py:51,66`).
읽기 전 정리: 본점은 월요일 휴무인데 월요일 예약이 받아지고, 일요일이 「월요일 휴무」로 거절된다. 한도 12개인 호두 깜빠뉴가 같은 날 11:00 · 12:00에 10개씩 20개 받아진다(재현 표 5경우 중 3경우가 규칙과 다르다).

## 1. 왜 그런가

요청 `/reservations/new/`(POST)를 따라간 길:

| 순서 | 코드 | 하는 일 |
|---|---|---|
| 주소 | `reservations/urls.py:8` | `new/` → `views.reservation_new` |
| 입력 해석 | `reservations/views.py:30-39` | 매장 · 상품 · 수량 · 날짜 · 시각을 읽는다 |
| 시각 만들기 | `views.py:41-43` | `now`(서울 시각) · `pickup_at`(서울 시각, aware) · 매장 픽업 설정 |
| 수량 · 날짜 범위 | `views.py:47-50` | RP5 → RP4 순서로 확인(제약 1의 순서 그대로) |
| **휴무 판정** | **`views.py:51-52`** | `int(pickup_date.strftime("%w")) == setting.closed_weekday` |
| 영업시간 · 2시간 | `views.py:54-61` | RP2 → RP3 |
| **하루 한도** | **`views.py:63-70`** | 한도 = `DailyCapacity` 행 또는 기본 20. `already` = `Reservation.objects.filter(store, product, pickup_at=pickup_at)`의 수량 합 |
| 저장 · 알림 | `views.py:78-84` | 예약 1건 + 알림 1건 |

- 요일 기준이 서로 다르다. `PickupSetting.closed_weekday`는 0=월 … 6=일(`models.py:14`, 업무 규칙 RP1). `strftime("%w")`는 0=일, 1=월 … 6=토다.
- `pickup_at=pickup_at`은 시각까지 같은 예약만 고른다(날짜가 같은지 보지 않는다).

### 읽은 대로 계산한 값 ↔ 화면 결과 (본점: 월요일 휴무, closed_weekday=0, 호두 깜빠뉴 한도 12)

| 경우 | 코드를 읽은 대로 계산 | 읽은 결과 | 재현 표의 화면 결과 | 맞나 |
|---|---|---|---|---|
| (a) 12-07(월) 11:00, 2개 | `%w`=1, 1==0 거짓 → 휴무 분기를 지나 RP2 · RP3 통과, `already`=0, 0+2≤12 → 저장 | 예약 완료 | 「예약 완료: 확인 번호 P00001」 | 맞다 |
| (b) 12-06(일) 11:00, 2개 | `%w`=0, 0==0 참 → `WEEKDAYS[0]`=「월」 → 「선택한 날(월요일)은 본점 휴무일입니다.」 | 거절(월요일 휴무 문구) | 같은 문구 | 맞다 |
| (c) 12-02 11:00에 10개 있고 12:00에 3개 | `already`는 `pickup_at`=12:00인 예약 합 = 0(10개는 11:00) → 0+3≤12 → 저장 | 예약 완료 | 「예약 완료: 확인 번호 P00002」 | 맞다 |
| (c') 12:00에 10개를 더 넣어 | 마찬가지로 `already`=0 → 0+10≤12 → 저장 | 11:00 10개 + 12:00 10개 = 20개 접수 | 예약 현황 표에 「한도 초과」 | 맞다 |
| 같은 날 12:00에 2개(한도를 딱 채움) | `already`=0 → 0+2≤12 → 저장 | 예약 완료 | 예약 완료 | 맞다(규칙과 우연히 같다) |
| 다른 날(12-03) 10개 있고 12-02 12:00에 10개 | `already`=0 → 저장 | 예약 완료 | 예약 완료 | 맞다(규칙과 같다) |

세 결과 (a) (b) (c)가 모두 위 두 줄로 나오므로 이 두 줄을 원인으로 본다. 한도 줄(66줄)만으로는 (a) (b)가, 휴무 줄(51줄)만으로는 (c)가 설명되지 않는다. 시간대는 `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`(`bakery/settings.py:59,61`)라 날짜 판단이 서울 시각이다.

## 2. 두 증상은 한 원인인가

**둘이다.**

| | 휴무 요일 판단 | 하루 한도 계산 |
|---|---|---|
| 코드 | `views.py:51` | `views.py:66` |
| 잘못 | 요일 번호 기준이 다르다(`%w` 일=0 ↔ 설정 월=0) | 합계를 「같은 날」이 아니라 「같은 시각」으로 거른다 |
| 규칙 | RP1 | RP6 |

다른 줄 · 다른 잘못이다. 다만 같은 함수 · 같은 파일 안이라 고치는 파일은 하나다.

## 3. 고칠 방법 두 가지

공통: 안내 우선순위(RP5 → RP4 → RP1 → RP2 → RP3 → RP6, 제약 1) · 문구와 숫자(제약 3) · 예약 1건 + 알림 1건 저장(제약 2)을 그대로 둔다. 판단 순서를 바꾸는 방법은 세우지 않는다(제약 1).

| | 방법 A: `reservation_new`의 두 줄을 고친다 | 방법 B: 두 판단을 새 모듈(`reservations/rules.py`)의 함수로 옮기고 뷰가 부른다 |
|---|---|---|
| 하는 일 | 휴무 비교를 `pickup_date.weekday()`(월=0)로 바꾼다. 한도 합계를 「픽업 날짜(서울 시각)의 하루 범위(그날 00:00 이상 · 다음 날 00:00 미만)」의 예약 합으로 바꾼다 | 요일 판단 · 하루 합계를 새 파일의 함수로 만들고 뷰에서 부른다 |
| 바꾸는 파일 | `reservations/views.py` (1개) | `reservations/views.py` + 새 파일 (2개 이상) |
| 화면 값 · 문구 | 그대로(문구 · 순서 · 숫자는 건드리지 않는다) | 그대로 |
| 영향받는 다른 화면 | 없다(같은 뷰 한 곳). 예약 현황 표는 한도 초과 예약이 줄어 「한도 초과」가 사라진다 | 같다 |
| 위험 | 날짜 경계: 08:00 서울 예약은 UTC로는 전날이라 UTC 날짜로 거르면 틀린다 → 서울 시각 기준 범위로 해야 한다(`status.py:25`도 서울 시각 날짜로 묶는다) | 같은 위험 + 파일이 늘고, 규칙 · 판단 순서가 뷰와 모듈에 갈라진다 |

추천: **방법 A**. 바꾸는 파일이 1개로 적고 화면 값이 그대로이며, 판단 순서가 한 함수에 그대로 남는다. 한 파일이므로 「규칙이 한 곳에 남는지」 비교는 필요 없다.

(`status.py`와 규칙 날짜 정의를 공유하게 하는 방법은 파일이 2개가 되고 요청 범위(예약 현황 표는 화면 표시용)를 넘어 세우지 않았다.)

## 4. 바꿀 파일이 왜 그 파일인가 — 쓰는 곳 검색 결과

| 검색어 | 찾은 곳 | 뜻 |
|---|---|---|
| `closed_weekday` · `%w` | 판정은 `views.py:51-52`뿐. 그 밖: `models.py:14,18`(필드 · 표시), `seeding.py:34`, `tests/flow.py:5,40`, 마이그레이션 | 휴무를 판정하는 곳은 `reservation_new` 한 곳이다. 모델은 값을 저장 · 표시만 한다(0=월은 규칙대로) |
| `Reservation.objects` · `pickup_at` | 한도 합계는 `views.py:66`뿐. 그 밖: `views.py:78`(저장), `status.py:23,25`(표시용 합), `models.py:36` | 접수 때 합계를 내는 곳은 `reservation_new` 한 곳이다 |
| `DailyCapacity` · `RESERVATION_DEFAULT_DAILY_LIMIT` · `daily_limit` | `views.py:63-64` · `status.py:21,34`(표시용) · `models.py` · `seeding.py` | 한도 값을 읽는 곳은 접수(`views.py`)와 현황 표(`status.py`) 둘, 값 자체는 이번에 안 바꾼다 |
| `reservation_new` | `reservations/urls.py:8` 한 곳. `bakery/urls.py:5`가 `reservations/`를 잇는다 | 이 뷰를 쓰는 화면은 `/reservations/new/` 하나다 |
| `daily_status` · `_status.html` | `views.py:26,38,74,84` · `templates/reservations/new.html:23` · `done.html:11` · `_status.html:12`(`row.over`) | 현황 표는 접수 화면과 완료 화면 둘에 붙는다. 값은 저장된 예약에서 계산하므로 접수가 바뀌면 표 내용만 달라진다 |
| `reservations:new`(링크) | `templates/partials/nav_extra.html:2` · `done.html:10` | 링크일 뿐 판단 코드를 쓰지 않는다 |

- `reservations/views.py`: 두 줄 모두 여기다. 다른 파일에 같은 판단이 없다.
- `status.py`는 요일 판정이 없고, 날짜 묶음은 이미 서울 시각 날짜(`status.py:25`)라 규칙과 맞는다. 바꾸지 않는다.
- `models.py`: 설정값 정의가 규칙(0=월)과 맞는다. 바꾸지 않는다.
- 템플릿: 표시만 한다. 바꾸지 않는다.

## 5. 고치면 어디까지 영향이 가나

### 바꿀 파일 · 건드리지 않을 파일

- 바꿀 파일(방법 A): `reservations/views.py`
- 건드리지 않을 파일: `reservations/status.py` · `reservations/models.py` · `reservations/urls.py` · `reservations/seeding.py` · `templates/reservations/` · `bakery/settings.py` · `bakery/diagnostics.py` · `catalog/` 전체(문제 1 · 2) · `harness/` · `docs/` · 테스트와 제공 테스트 도구

### 함께 영향받는 화면

- 같은 코드를 쓰는 다른 화면은 없다(`reservation_new`는 `/reservations/new/`만).
- 예약 현황 표(`status.py:daily_status` → `_status.html`, 접수 화면과 완료 화면 아래): 코드는 그대로지만, 한도를 넘는 예약이 더는 들어오지 않으니 「한도 초과」 표시가 사라진다.

### 지킬 기능 후보

| 기능 | 체크리스트 `notes/keep-3.md`에 | 이유 |
|---|---|---|
| OK 규칙을 지킨 예약은 받고 예약 1건 · 알림 1건 저장 | 없음 | 같은 함수의 저장 줄(제약 2). 고치다 판단 흐름이 바뀌면 깨진다 |
| RP2 영업시간 · 마감 30분 전 | 있음(예시, ★) | 휴무 분기의 else에 들어 있다(`views.py:53-61`) |
| RP3 2시간 뒤부터 | 없음 | 같은 else 안 |
| RP4 7일 이내 | 없음 | 휴무 줄 바로 앞의 분기 |
| RP5 1~10개 | 없음 | 첫 분기 |
| RP6 한도를 넘으면 남은 수량 안내 | 없음 | 한도 줄 가까이(같은 if 안) |
| PRIO 우선순위 | 없음 | 판단 순서가 한 if/elif 사슬이라 줄을 건드리면 영향 |
| **예약 현황 표의 합계 · 한도 · 「한도 초과」** | 없음 → **새 기능** | 접수가 바뀌면 표 내용이 달라진다 |

위 기능이 체크리스트에 없다. 모두 테스트로 지켜야 한다. 체크리스트에 한 줄씩 더해 주세요(예약 현황 표는 새 기능).
