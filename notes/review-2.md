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
