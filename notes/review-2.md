# 문제 2 회원가 — 코드 리뷰 (review-diff)

기준점: `baseline-2` · 검증 기준: `harness/CONTRACT-2.md` · 요청: `docs/request-2.md` · `docs/rules-2.md`
결론: **필수 수정 없음.** 검사 명령은 모두 통과했고 약속한 범위 안에서 고쳤다.

## 확인 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 파일이 승인한 3개 안에만 있나 | 그렇다 | `git status`에 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`만 수정으로 나온다. 새 파일은 없다. |
| 범위 | 테스트 · 검증 도구 · 제공 테스트 도구 · seed · `bakery/diagnostics.py` · `bakery/settings.py`가 그대로인가 | 그대로다 | `git diff baseline-2`에 이 파일들이 없다. `MEMBER_DISCOUNT_RATES`는 `bakery/settings.py:69`에 그대로 있다. |
| 범위 | 바꾼 줄이 일반적인 코드인가 | 그렇다 | 테스트 값에 맞춘 분기나 상수가 없다. 회원가 계산은 `member.py:member_price` 한 곳이고, 상세 · 장바구니 · 주문이 `shop_views.py`에서 그것을 부른다. |
| 기능 | 일반 등급에 모든 화면에서 정가가 보인다 | 통과 | `통과 ★ 일반 등급에는 모든 화면에서 정가가 보인다 (P1 · 테스트 2개)`. `unit_price_for`가 `basic`이면 정가를 그대로 돌려준다(`shop_views.py:14-15`). |
| 기능 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 통과 | `통과 ★ … (P2 · 테스트 3개)` |
| 기능 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액의 합이다 | 통과 | `통과 ★ … (P3 · 테스트 3개)` |
| 기능 | 헤더 배너의 할인율은 실제 적용 할인율과 같다 | 통과 | `통과 ★ … (P4 · 테스트 1개)` |
| 기능 | 「영향 범위」 표에 없는데 영향을 받는 기능이 있나 | 없다 | `member_price` · `member_rate`를 쓰는 곳은 `product_list.html:22` · `header_extra.html:11` · `shop_views.py`뿐이다(grep). 주문 완료 화면은 저장한 줄 단가를 보여 주므로 `order_create`가 바뀐 만큼 영향을 받는데, 이 기능은 표에 있다. |
| 요청 | 금액이 모든 화면에서 P1~P4대로 같다 | 통과 | `통과 장바구니 단가도 상세 화면의 회원가와 같다 (C1 · 테스트 1개)` |
| 요청 | 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 통과 | `통과 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1 · 테스트 1개)` |
| 요청 | 할인율은 설정 한 곳에서만 읽고 하드코딩이 없다(제약 1 · 2) | 통과 | `통과 … (G2 · 테스트 1개)`. `MEMBER_DISCOUNT_RATES` 참조는 `member.py:16` 하나다. 배너는 `{% member_rate member_tier %}%`로 값을 읽는다. |
| 요청 | 금액 표시 형식과 화면 구성이 그대로다(제약 4) | 확인됨 | `templates/catalog/`는 바뀌지 않았다. `header_extra.html`은 `{% load member %}`와 배너 문구의 숫자 자리만 바뀌었다. |

리뷰가 돌린 검사 출력(`--label` 없음):

```
[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개
[회귀 테스트] 4개 중 4개 통과
[재현 테스트] 3개 중 3개 통과
[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과
```

`[범위]` 줄은 `--label after`에서만 나온다. 같은 내용을 `check.py 2 --label after`가 냈다: `[범위] 통과 — baseline-2 뒤 바꿀 파일 3개 중 3개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`.

## 지적

| 구분 | 파일:줄 | 무엇이 문제인가 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/shop_views.py:14-16` | 장바구니와 주문의 등급 갈림길이 `unit_price_for`로 바뀌면서, `basic`이 아닌 등급은 모두 `member_rate(tier)`를 부른다. 설정에 없는 등급이 세션에 있으면 `KeyError`가 난다. 이전에는 `tier == "gold"`가 아니면 정가였다. | 세션에는 `set_tier`가 `TIERS`(`basic` · `gold`)만 넣으므로(`shop_views.py:37-38`) 지금은 문제 없다. 등급을 늘릴 때 `MEMBER_DISCOUNT_RATES`에도 함께 넣으면 된다. 추측: 세션 값을 직접 바꾸는 경우는 확인하지 못했다. |
| 참고 | `harness/CONTRACT-2.md` 「영향 범위」 | 표는 장바구니 · 주문의 「일반 등급 갈림길」을 `else: unit_price = product.price`로 적었다. 이제 그 자리는 `unit_price_for`의 `basic` 분기다. 줄 번호도 옮겨졌다. | 「문제 기록」 절은 베이스라인 뒤에도 고칠 수 있으므로 필요하면 표 설명만 맞춘다. 검사에는 영향이 없다. |

---

# 두 번째 리뷰 (code-review) — `baseline-2` ~ `fixed-2`

방식: Spec(`docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`)과 Standards(CLAUDE.md 「공통 규칙」) 두 축. 코딩 기준 문서 · 이슈 트래커 · 용어집 · 설계 결정 기록은 이 저장소에 없어 건너뛰었다.
결론: **Spec 필수 수정 없음 · Standards 필수 수정 없음.** 참고 3건. 리뷰가 돌린 검사: 회귀 4/4 · 재현 3/3 · `test_2_ids` 3/3, `[영향 범위]` 바꿀 코드 6곳 · 테스트 없는 기능 0개.

## Spec (필수 수정: 없음)

| 규칙 | 확인한 곳 | 결과 |
|---|---|---|
| P1 일반 등급은 정가 | `catalog/shop_views.py:12-16` `unit_price_for`가 basic이면 `product.price`를 그대로 돌려준다. 장바구니(70줄)와 주문(89줄)이 이 함수를 쓴다. 목록과 상세는 `show_member_price`가 거짓이라 정가만 보인다. | 맞음 |
| P2 · P3 같은 값 | 목록 템플릿 · 상세 · 장바구니 · 주문이 모두 `member_price` 하나를 거친다. 줄 금액은 `unit_price * quantity`다. | 맞음 |
| P4 · 제약 1 | `member_rate`가 설정을 읽는 유일한 곳이다(`catalog/templatetags/member.py:13-16`). 배너(`templates/partials/header_extra.html:11`)와 가격 계산이 같은 값을 쓴다. 15%로 바꾸면 4,350원은 3,690원, 배너는 「골드 회원 15% 할인」이 된다. | 맞음 |
| 제약 2 | 화면 코드(뷰 · 템플릿)에 `0.9` · `10%` · 끝자리 버림 규칙이 남아 있지 않다(grep). 버림 규칙은 공용 계산 함수 `member_price` 한 곳에만 있다. | 맞음 |
| 제약 3 | `bakery/settings.py`는 diff에 없다. `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` 그대로다. | 맞음 |
| 제약 4 | 금액 표시는 템플릿의 `\|won` 필터가 그대로이고, 배너 문구 형식도 같다. | 맞음 |
| 테스트에 맞춘 분기 · 상수 | 분기는 등급 하나(`tier == "basic"`)뿐이다. | 없음 |

## Standards (필수 수정: 없음)

- 바꾼 앱 파일이 3개뿐이고 모두 원인에 직접 관련된다. 테스트 · harness · seed · diagnostics · docs는 diff에 없다.
- 공통 규칙의 「어떤 입력에도 맞는 일반적인 코드」를 지킨다.

## 참고 (possible — 가설, 모두 고치지 않아도 된다)

| 파일:줄 | 내용 | 조치 |
|---|---|---|
| `catalog/shop_views.py:14` | basic 분기가 하드코딩이다. 이 분기는 P1을 지킨다. basic을 `member_price`에 넣으면 정가의 10원 미만이 버려진다(예: 정가 4,355원 → 4,350원). 지금 데이터에서는 문제가 없다(추측). | 이유를 한 줄 주석으로 남기면 좋다. |
| `catalog/shop_views.py:7` | possible 계층 역전. 뷰가 템플릿태그 모듈에서 계산 함수를 가져온다. 동작에는 문제가 없다. | 계산을 `catalog/pricing.py` 같은 순수 모듈로 옮기면 더 깔끔하나, 파일이 늘어 「바꿀 파일」 범위를 넘으므로 이번에는 보류. |
| `catalog/shop_views.py:24` | possible 불필요한 일반화. basic 등급에서도 `member_price(...)`를 계산하지만 화면에는 쓰이지 않는다(`show_member_price` 거짓). 해롭지 않다. | 지금대로 둬도 된다. |
