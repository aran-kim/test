# 문제 2 회원가 — 원인 분석 (코드는 고치지 않았다)

근거: `docs/request-2.md` · `docs/rules-2.md` · `notes/problems.md` · `harness/CONTRACT-2.md` 「문제 기록」 · `harness/results/2/measure-analysis.json`(`measure.py 2 --label analysis`)과 직접 열어 본 코드.
작성: 문제 2 담당 서브에이전트(`analyze-cause` 절차). 메인 대화가 핵심 줄을 다시 열어 확인했다(`catalog/shop_views.py:70,92`).

## 1. 왜 다른가

골드 회원, 호두 깜빠뉴(정가 4,350원, 할인율 10%)를 따라간 길:

| 화면 | 요청 주소 → 뷰 | 금액을 계산하는 코드 | 설정을 읽나 |
|---|---|---|---|
| 목록 | `catalog/urls.py:8` → `views.product_list` → `product_list.html:22` | `catalog/templatetags/member.py:14-18` `member_price` 필터: `price*(100-rate)//100`, 이어서 `- x % 10` | 읽는다(`member.py:16`) |
| 상세 | `urls.py:10` → `shop_views.product_detail` → `product_detail.html:9` | `shop_views.py:17-19`: 같은 식 | 읽는다(`shop_views.py:17`) |
| 장바구니 | `urls.py:12` → `shop_views.cart_view` → `cart.html:13,15,20` | `shop_views.py:70`: `int(Decimal(price*0.9).quantize(Decimal("1E1"), ROUND_HALF_UP))` | 아니오(`0.9` 직접) |
| 주문 | `urls.py:15` → `shop_views.order_create` → 저장 `OrderLine` → `urls.py:16` `order_complete.html:12,14,19` | `shop_views.py:92`: `int(price*0.9) // 10 * 10` | 아니오(`0.9` 직접) |
| 배너 | `base.html:57` → `partials/header_extra.html:11` | 문구 「골드 회원 10% 할인」을 직접 적음 | 아니오 |

### 읽은 대로 계산한 값 ↔ 화면에 보인 값

| 화면 | 계산 | 읽은 값 | 잰 값(`measure-analysis.json`) | 맞나 |
|---|---|---|---|---|
| 목록 | 4,350 × 90 ÷ 100 = 3,915 → 3,915 − 5(10원 미만 버림) | 3,910원 | 3,910원 | 맞다 |
| 상세 | 같은 식 | 3,910원 | 3,910원 | 맞다 |
| 장바구니 단가 | 4,350 × 0.9 = 3,915 → 10 단위로 **반올림**(ROUND_HALF_UP, 3,915는 딱 가운데) → 3,920 | 3,920원 | 3,920원 | 맞다 |
| 장바구니 합계 | 3,920 × 2 | 7,840원 | 7,840원 | 맞다 |
| 주문 | 4,350 × 0.9 = 3,915 → `int` 3,915 → `// 10 * 10` = 3,910, × 2 | 7,820원 | 7,820원 | 맞다 |
| 배너 | 문구를 그대로 | 「골드 회원 10% 할인」 | 같음 | 맞다 |

3,910원과 3,920원이 모두 읽은 코드로 나온다. 장바구니만 「반올림」이고 나머지는 「버림」이라는 차이가 원인이다. 후보를 하나로 좁혔고 버린 후보는 없다.

- 장바구니와 주문은 설정을 읽지 않고 `0.9`를 적어서, 설정을 15%로 덮어쓰면 따라가지 않는다(측정: 설정 반영 화면 2/5, 장바구니 X(3,920원), 주문 X(3,910원), 배너 X).
- 추측: 다른 정가에서는 `0.9` 부동소수 오차(`int(price*0.9)`가 1원 모자라는 경우)가 더 있을 수 있다. 이번 정가에서는 확인하지 않았다.

## 2. 15%로 바꿀 곳 세기 (지금 코드)

| 곳 | 파일:줄 | 설정을 따르나 |
|---|---|---|
| 설정 | `bakery/settings.py:69` | (고칠 곳 1) |
| 장바구니 단가 | `catalog/shop_views.py:70` | 아니오(`0.9`) |
| 주문 단가 | `catalog/shop_views.py:92` | 아니오(`0.9`) |
| 헤더 배너 | `templates/partials/header_extra.html:11` | 아니오(`10%` 문구) |
| (따르는 곳) 목록 · 상세 | `member.py:16` · `shop_views.py:17` | 예 |

설정 1 + 따르지 않는 곳 3 = **4곳**. 측정 출력과 같다(`설정 참조 2곳: shop_views.py:17, member.py:16` / `하드코딩 3곳: shop_views.py:70, :92, header_extra.html:11` / `15%로 바꿀 곳: 4곳`).

- G2는 설정 참조 1곳을 요구한다. 지금은 2곳이라 이것도 줄여야 한다. 따라서 설정을 읽는 코드는 한 곳(`member.py`)만 남아야 한다.
- 제약 2에 걸리는 또 하나: 상세 뷰가 「10원 미만 버림」을 직접 적었다(`shop_views.py:19`). 계산을 한 곳으로 모을 때 같이 옮긴다.

## 3. 어떻게 고칠까 — 방법 두 가지

공통: 한 곳에서 계산해 모든 화면이 쓰게 한다. 쓸 수 없는 방법: 설정을 코드 안에서 바꾸는 방법(제약 3), 화면마다 `0.85` 같은 숫자를 고치는 방법(제약 1 · 2).

| | 방법 A: 기존 `member.py`에 모으기 | 방법 B: 새 `catalog/pricing.py`에 모으기 |
|---|---|---|
| 하는 일 | `member_price`에 「정가 · 등급 → 회원가」(설정 읽기 + 10원 미만 버림)를 두고, 상세 · 장바구니 · 주문 뷰가 그것을 부른다. 같은 파일에 할인율을 돌려주는 태그를 더하고 `header_extra.html`이 그것으로 문구를 만든다 | 새 모듈에 회원가 함수와 할인율 함수를 두고, 뷰 3곳 · 필터 · 배너(컨텍스트 프로세서 경유)가 부른다 |
| 바꾸는 파일 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html` (3개) | `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` (5개) |
| 화면 값 | 그대로(규칙 P2 · P3 · P4). 장바구니만 3,920 → 3,910원으로 규칙을 따른다 | 같다 |
| 설정 참조 · 하드코딩 | 1곳 · 0곳 | 1곳 · 0곳 |
| 영향받는 다른 화면 | 목록의 회원가 칸(같은 필터), 모든 화면 헤더 | 같다 + 컨텍스트 프로세서가 모든 화면에 값을 더 넘긴다 |
| 위험 | 뷰가 템플릿 태그 모듈을 불러 쓰는 모양이 어색하다. `member_price`는 할인율 0(일반)에서도 10원 미만을 버려, 일반 등급 경로는 정가를 그대로 써야 한다(P1) | 같은 위험. 파일이 늘어 바꿀 범위가 넓다 |

### 추천: 방법 A

- 화면 값이 같고 바꾸는 파일이 적은 쪽(3개 < 5개)이다.
- 두 방법 모두 규칙 계산이 한 곳에 남는다.
- 일반 등급은 정가를 그대로 보이도록(P1) 호출하는 쪽의 갈림길(`shop_views.py:68,91`의 `else: unit_price = product.price`)을 남긴다.
- 하네스의 `harness/problems/p2_member_price.py:26`에는 `catalog/pricing.py`가 적혀 있다. 새 파일을 쓴다고 가정한 목록으로 보인다(추측). 방법 A는 이 파일을 만들지 않는다.

## 4. 바꿀 파일이 왜 그 파일인가 — 쓰는 곳 검색 결과

| 검색어 | 찾은 곳 | 뜻 |
|---|---|---|
| `MEMBER_DISCOUNT_RATES` | `bakery/settings.py:69` · `shop_views.py:17` · `member.py:16` | 설정 정의 1 + 읽는 곳 2. 읽는 곳을 한 곳으로 모아야 G2(1곳) |
| `member_price` | `member.py:14` · `product_list.html:22`(필터) · `shop_views.py:19,22`(상세의 지역 변수) · `product_detail.html:9` | 이미 있는 회원가 필터는 목록만 쓴다. 뷰는 따로 계산한다 |
| `0.9` · `10%` | `shop_views.py:69,70,92` · `header_extra.html:11` | 직접 적은 곳 4줄 |
| `unit_price` | `shop_views.py:70,72,73,92,94,96` · `cart.html:13` · `order_complete.html:12` · `models.py:128`(OrderLine 필드) | 장바구니 · 주문이 따로 계산하고, 주문 화면은 저장된 값을 보여 준다 |
| `header_extra` | `templates/base.html:57` | 배너는 모든 화면이 쓴다 |
| `show_member_price` · `member_tier` | `context_processors.py:9,11` · `shop_views.py:23` · `header_extra.html:6,7,11` · `product_list.html:14,22` | 등급 값은 이미 컨텍스트에 있다. 바꿀 이유 없음 |
| `shop_views` · `templatetags` | `catalog/urls.py:3,10-16` · 그 외 앱 코드에는 없음 | 뷰 모듈 · 필터를 쓰는 곳은 URL 연결과 목록 템플릿뿐이다 |

- `catalog/templatetags/member.py`: 회원가 규칙의 한 곳이 될 곳이다. 이미 설정을 읽고 버림을 하고 있다.
- `catalog/shop_views.py`: 상세 · 장바구니 · 주문이 각자 계산(`:17-19`, `:70`, `:92`)하므로 이 부분을 한 곳을 부르게 바꾼다.
- `templates/partials/header_extra.html`: 배너 문구(`:11`)를 설정에서 오게 한다.
- 다른 파일을 안 바꾸는 이유:
  - `context_processors.py`는 등급만 넘기고 할인율은 만들지 않는다(방법 A에서는 필요 없다).
  - `cart.html` · `order_complete.html` · `product_detail.html` · `product_list.html`은 값을 `won` 필터로 찍을 뿐이라 표시 형식(제약 4)이 그대로다.
  - `models.py`는 필드를 바꿀 이유가 없다.

## 5. 고치면 어디까지 영향이 가나

### 바꿀 파일 · 건드리지 않을 파일

- 바꿀 파일(방법 A): `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py`(값은 운영팀, 제약 3) · `catalog/context_processors.py` · `catalog/views.py` · `catalog/models.py` · `catalog/urls.py` · `catalog/templatetags/bakery_format.py` · `templates/catalog/*` · `templates/base.html` · `reservations/` · `catalog/seeding.py` · `reservations/seeding.py` · `bakery/diagnostics.py` · `harness/` · `docs/`

### 함께 영향받는 화면

- 상품 목록의 골드 회원가 칸(`member_price` 필터를 같이 쓴다)
- 모든 화면의 헤더 배너(`base.html:57`) — 메인 대화 확인: 픽업 예약 화면(`templates/reservations/new.html` · `done.html`)도 `base.html`을 확장하므로 이 배너를 실행한다
- 상세 · 장바구니 · 주문 완료(직접 고치는 화면)

### 지킬 기능 후보

| 기능 | `notes/keep-2.md`에 | 이유 |
|---|---|---|
| P1 일반 등급은 정가 | 있음(예시 한 줄, ★) | 일반 경로가 같은 함수를 지나지 않게 남겨야 한다 |
| P2 골드 회원가(버림) · 목록 · 상세 · 장바구니 · 주문 | 없음 → 추가 필요 | 계산을 옮기는 핵심 |
| P3 줄 금액 · 합계 | 없음 → 추가 필요 | 장바구니 · 주문 뷰의 줄 계산이 바뀐다 |
| P4 헤더 배너 문구 = 적용 할인율 | 없음 → 추가 필요 | 배너가 설정에서 오게 바뀐다 |
| 주문 완료 화면의 금액 | 없음 → **새 기능** | 저장된 `OrderLine` 값을 보인다 |
| 목록의 골드 회원가 칸 | 없음 → **새 기능**(문제 1 F-CATALOG와 별개) | 같은 필터를 쓴다 |

체크리스트에 한 줄씩 더해 주세요.
