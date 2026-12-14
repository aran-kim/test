# 문제 3 픽업 예약 — 코드 리뷰 (review-diff)

비교 기준: `fixed-2`(문제 2를 고친 커밋) · 테스트는 `baseline-3` 그대로 · 검증 기준: `harness/CONTRACT-3.md` · 요청: `docs/request-3.md` · `docs/rules-3.md`
결론: **필수 수정 없음.** 필수 수정 없이 통과한다.

## 확인 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 파일이 승인한 「바꿀 파일」 안에만 있나 | 지켰다 | `git status --short`에 ` M reservations/views.py` 하나만 있다. 새 파일도 없다. CONTRACT-3 「바꿀 파일」도 `reservations/views.py` 하나다. |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · 진단 파일이 그대로인가 | 그대로 | `git diff baseline-3 --stat -- reservations/tests harness`가 비었다. `git diff fixed-2`에는 `views.py`만 나온다. |
| 범위 | 바뀐 줄이 일반적인 코드인가(테스트 값에 맞춘 분기 · 상수) | 일반적이다 | `views.py:51`은 `pickup_date.weekday()`와 설정값 비교다. `views.py:66-69`는 날짜에서 계산한 하루 범위로 거른다. 하드코딩한 날짜나 숫자는 없다. |
| 요청 | RP1: 휴무 요일 비교 | 규칙과 같다 | `views.py:51`이 월=0 … 일=6으로 `closed_weekday`(`models.py:14`, 0=월)와 같은 기준이다. 안내 문구(`views.py:52`)는 그대로다. |
| 요청 | RP6: 같은 날 다른 시각 합계 | 규칙과 같다 | `views.py:66-73`이 그날 00:00 이상 ~ 다음 날 00:00 미만의 합계를 구한다. 한도 값(`views.py:63-64`)과 안내 문구(`views.py:75`)는 그대로다. |
| 요청 | 재현 테스트 C1 · C2 | 통과 | `[재현 테스트] 2개 중 2개 통과` |
| 특히 확인 (1) | 안내 우선순위(RP5 → RP4 → RP1 → RP2 → RP3 → RP6) · 문구 · 숫자 | 그대로 | `views.py:47-75`의 if/elif 순서와 문구가 `fixed-2` 대비 바뀌지 않았다. diff에서 바뀐 곳은 51줄 조건식과 한도 합계 줄뿐이다. 우선순위 테스트(PRIO)도 통과한다. |
| 특히 확인 (2) | 하루 한도 날짜 범위가 서울 시각 기준인가 | 서울 기준이다 | `views.py:66-67`이 `timezone.make_aware`로 `pickup_date`와 다음 날 `date`의 자정을 기본 시간대로 만든다. 기본 시간대는 `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`(`bakery/settings.py:59,61`)다. `status.py:25`의 서울 날짜 묶음과 같은 기준이다. `pickup_at__gte/__lt` 반열린 구간이라 자정 경계도 겹치거나 빠지지 않는다. |
| 특히 확인 (3) | 예약 저장 · 알림 | 그대로 | `views.py:83-88`이 `fixed-2` 대비 바뀌지 않았다. OK 테스트가 예약 1건 · 알림 1건으로 통과한다. 거절 때 저장하지 않는 흐름(`views.py:77-80`)도 그대로다. |
| 기능 유지 | 영향 범위 표의 기능 | 모두 통과 | 아래 검사 출력 |
| 직접 확인 못 함 | 화면에서 직접 보기(월요일 · 일요일 · 한도 초과) | 확인 못 함(추측) | 서버를 띄워 보지 않았다. 같은 조건을 테스트(C1 · C2 · E1~E9 계열)가 대신 지킨다. |

리뷰가 돌린 검사 출력(`--label` 없음):

```
[영향 범위] 바꿀 코드 4곳 → 영향을 받는 기능 10개 · 그중 테스트가 없는 기능 0개
[회귀 테스트] 8개 중 8개 통과 (★ 8개 중 8개)
[재현 테스트] 2개 중 2개 통과 (C1 · C2)
[그 밖의 테스트] test_3_ids.py — 2개 중 2개 통과
```

`[범위]` 줄은 `--label after`에서만 나온다. 같은 내용을 `check.py 3 --label after --base fixed-2`가 냈다: `[범위] 통과 — fixed-2 뒤 바꿀 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`.

## 지적

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `reservations/views.py:66-67` | `make_aware`가 기본 시간대(Asia/Seoul)에 기대는 암묵적 서울 기준이다. 지금 설정에서는 맞다. 이 줄이 `pickup_at`(`views.py:42`) 생성과 같은 방식이라 일관성은 있다. | 조치 불필요. 시간대 설정이 바뀔 가능성이 있으면 `timezone.get_current_timezone()`을 명시하면 된다. |
| 참고 | `reservations/status.py` | 접수는 서울 날짜 범위, 현황 표는 서울 날짜 묶음(`status.py:25`)으로 합을 낸다. 두 계산이 따로 있지만 지금은 기준이 같다. 한도 초과 예약이 더 들어오지 않으니 현황 표의 「한도 초과」 표시는 줄어든다. 승인 범위 밖이라 건드리지 않았다. | 조치 불필요(`notes/analysis-3.md`에 이미 적힌 영향이다). |

---

# 두 번째 리뷰 (code-review) — `fixed-2` ~ 지금 커밋

방식: Spec(`docs/request-3.md` · `docs/rules-3.md`(결정 테이블 E1~E9) · `harness/CONTRACT-3.md`)과 Standards(CLAUDE.md 「공통 규칙」) 두 축. 코딩 기준 문서 · 이슈 트래커 · 용어집 · 설계 결정 기록은 이 저장소에 없어 건너뛰었다.
결론: **Spec 필수 수정 없음 · Standards 필수 수정 없음.** 새 참고 없음. 리뷰가 돌린 검사: 회귀 8/8 · 재현 C1 · C2 2/2 · `test_3_ids` 2/2. `git diff fixed-2 HEAD`의 앱 코드는 `reservations/views.py` 하나(+9/−2)이고 나머지는 `notes/review-3.md`뿐이다.

## 직접 확인한 것

| 항목 | 확인한 곳 | 결과 |
|---|---|---|
| 휴무 요일 | `reservations/views.py:51` `pickup_date.weekday()`(월=0)를 `setting.closed_weekday`와 비교한다. `models.py:14,18`의 `'월화수목금토일'` 인덱싱도 0=월이라 기준이 맞다. 고치기 전 `%w`는 일=0이라 하루씩 밀렸다. 안내 문구(52줄)는 그대로다. | E2 · E3 맞음 |
| 하루 한도 | `views.py:66-73` `day_start`는 pickup_date 00:00, `day_end`는 다음 날 00:00이고 둘 다 `make_aware`로 만든다. `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`(`bakery/settings.py:59,61`)라 서울 시각이다. 반열린 구간(`gte`/`lt`)이라 자정 경계에서 겹치거나 빠지지 않는다. `store=store, product=product`로 걸러 다른 매장 · 상품이 섞이지 않는다. | E8(10+3>12 → 남은 2개) · E9(10+2=12 → 통과) 맞음 |
| 취소 · 거절 예약 | `Reservation`에 상태 필드가 없다. 거절하면 저장하지 않으므로(`views.py:77-80`) 합계에 들어갈 길이 없다. 취소 개념은 이 앱에 없다. | 해당 없음 |
| 우선순위 · 문구 · 숫자 (제약 1 · 3) | if/elif 순서(RP5 → RP4 → RP1 → RP2 → RP3 → RP6)와 문구, `settings.RESERVATION_*` 참조가 `fixed-2` 대비 바뀌지 않았다. | 그대로 |
| 저장 · 알림 (제약 2) | `views.py:83-88`이 바뀌지 않았다. 거절 때는 저장하지 않는다. | 그대로 |
| 테스트에 맞춘 분기 · 상수 | 바뀐 두 곳 모두 날짜에서 계산하는 일반 식이다. | 없음 |

## 지적

| 구분 | 내용 |
|---|---|
| Spec 필수 수정 | 없음 |
| Spec 참고 | 없음 |
| Standards 필수 수정 | 없음 |
| Standards 참고 | 없음. 첫 리뷰의 두 참고(`make_aware`가 기본 시간대에 기대는 점, `status.py`가 합계를 따로 내는 점)는 새 근거가 없어 다시 쓰지 않았다. |

확인하지 못한 것(추측): 서버를 띄워 화면에서 직접 해 보지는 않았다. 같은 조건을 C1 · C2와 회귀 테스트가 지킨다. 서머타임이 없는 Asia/Seoul이라 자정 `make_aware`의 모호함은 없다.
