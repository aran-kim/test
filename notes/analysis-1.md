# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

근거: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」과 직접 열어 본 코드.

## 1. 왜 느린가

요청 `/products/`를 따라간 길:

| 순서 | 코드 | 하는 일 | 쿼리 |
|---|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` | |
| 뷰 | `catalog/views.py:29` | 판매 중 상품을 종류 순서·이름순으로 가져온다. 연결된 데이터를 함께 가져오지 않는다(`select_related` · `prefetch_related` 없음) | 1 |
| 뷰 | `catalog/views.py:33` | `?category=`가 있으면 종류를 찾는다 | +1(종류를 골랐을 때만) |
| 뷰 | `catalog/views.py:37` · `:9-13` | 종류 필터의 종류 · 판매 중 상품 수 | 1 |
| 템플릿 | `templates/catalog/product_list.html:5` | `products\|length`가 쿼리셋을 한 번 읽어 결과를 담아 둔다. 아래 `for`는 그 결과를 다시 쓴다 | 0 |
| 템플릿 | `product_list.html:20` | `product.category.name` — 종류를 상품마다 따로 가져온다 | 상품당 1 |
| 모델 | `product_list.html:23` → `catalog/models.py:54` | `ingredient_names` — 재료를 상품마다 따로 가져온다 | 상품당 1 |
| 모델 | `product_list.html:24` → `models.py:62` | `stock_total` — 재고 합계를 상품마다 따로 계산한다 | 상품당 1 |
| 모델 | `product_list.html:27`(두 번) → `models.py:68` | `rating_summary` — 별점을 상품마다, 템플릿이 두 번 부르니 두 번 계산한다 | 상품당 2 |

원인 한 줄: 상품마다 연결된 데이터(종류 · 재료 · 재고 · 리뷰)를 **그 상품을 그릴 때마다 따로 DB에 묻는다**(N+1). 상품 1개당 쿼리 5개(1+1+1+2)가 늘어난다.

### 읽은 대로 계산한 쿼리 수 ↔ 잰 숫자

| 화면 | 계산 | 읽은 값 | 잰 값(`measure-repro.json`) | 맞나 |
|---|---|---|---|---|
| 케이크 (상품 20) | 20×5 + (상품 목록 1 + 종류 필터 1 + 종류 찾기 1) | 103 | 103 | 맞다 |
| 식빵·하드빵 (상품 120) | 120×5 + 3 | 603 | 603 | 맞다 |
| 전체 (상품 600) | 600×5 + (상품 목록 1 + 종류 필터 1) | 3,002 | 3,002 | 맞다 |

세 값이 모두 맞으므로 이 N+1을 원인으로 본다. 시간도 쿼리 수와 같이 늘었다(67ms → 354ms → 1,777ms).

## 2. 어떻게 고칠까 — 방법 두 가지

공통: 쿼리 수를 상품 수와 무관하게 만든다. 쓸 수 없는 방법 — 화면 결과 저장(`cache_page` 등)은 제약 2(R7)에, 페이지 나누기는 제약 1에 걸린다.

| | 방법 A: 뷰가 한꺼번에 가져오고, 모델 속성은 가져온 값을 읽는다 | 방법 B: 뷰가 목록용 값을 모두 계산해 넘기고, 템플릿이 그것을 읽는다 |
|---|---|---|
| 하는 일 | 뷰에서 `select_related("category")`와 재료 · 영업 매장 재고 · 숨기지 않은 리뷰의 `Prefetch`(`to_attr`)를 건다. 모델의 세 속성은 가져온 값이 있으면 그것으로 계산하고, 없으면 지금처럼 DB에 묻는다 | 뷰에서 같은 데이터를 가져온 뒤 행마다 재료 글 · 재고 · 별점 글을 계산해 새 필드로 붙인다. 템플릿이 그 필드를 읽는다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 쿼리 수(고친 뒤, 읽은 값) | 상품 목록 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 필터 1 = 5개(종류를 고르면 6개). 상품 수와 무관하다 | 같다 |
| 규칙 계산(R3 · R4 · R5) | 모델 한 곳에 그대로 둔다 | 뷰에 복사해 두 곳이 된다. 규칙이 바뀌면 둘 다 고쳐야 하고, 반올림(R5, 4.25 → 4.3)처럼 틀리기 쉬운 계산이 중복된다 |
| 영향받는 다른 화면 | 상품 상세 — `rating_summary`를 같이 쓴다(`product_detail.html:21`) | 없다(상세는 모델 속성을 그대로 쓴다) |
| 위험 | 속성에서 「가져온 값이 있나」 갈림길이 생긴다. 상세는 갈림길의 「없으면 지금처럼」 쪽을 탄다 | 목록과 상세가 같은 규칙을 따로 구현하게 된다 |

주의(둘 다): 재고와 리뷰를 쿼리 하나에 `Sum` 두 개로 합치면 두 표가 곱해져 합계가 틀린다. 그래서 재고와 리뷰는 따로 가져온다.

### 바꿀 파일이 왜 이 둘인가 — 쓰는 곳 검색 결과

| 검색어 | 찾은 곳 | 뜻 |
|---|---|---|
| `ingredient_names` · `stock_total` · `rating_summary` | 정의: `catalog/models.py:52,60,66`. 사용: `product_list.html:23,24,27` · `product_detail.html:21`(`rating_summary`만) | 세 속성은 목록 템플릿이 쓴다. 상세는 `rating_summary`만 쓴다 |
| `product_list` · `catalog/product_list.html` | 뷰 `catalog/views.py:27` · 연결 `catalog/urls.py:9` · 그리기 `views.py:40` | 이 뷰와 템플릿의 쌍은 한 곳뿐이다 |
| 연결된 데이터를 꺼내는 줄(`.ingredients` · `.stocks` · `.reviews` · `.category`) | `models.py:54,62,68`(상품마다 묻는 줄) · `product_list.html:20`(종류) · `shop_views.py:24-26`(상세, 자기 쿼리) · `reservations/views.py:21`(자기 쿼리에 `select_related` 이미 있음) | 목록의 N+1은 `models.py`의 세 줄과 `product_list.html:20`에서 나온다 |

- `catalog/views.py`: 쿼리셋을 만드는 곳(`views.py:29`)이고, 한꺼번에 가져오기는 쿼리셋에 건다. 종류 이름은 여기의 `select_related`로 끝난다.
- `catalog/models.py`: 상품마다 쿼리를 내보내는 줄이 여기다. 이 줄이 가져온 값을 쓰도록 바뀌어야 쿼리가 줄어든다. `rating_summary`는 상세도 쓰므로 「가져온 값이 없으면 지금처럼」 길을 남긴다.
- `templates/catalog/product_list.html`: 속성 이름으로 부를 뿐이라 이름과 값이 그대로면 바꿀 이유가 없다(방법 A). 방법 B는 이 템플릿을 바꿔야 해서 파일 수는 같지만 규칙 계산이 둘로 갈라진다.

### 추천: 방법 A

- 두 방법 모두 파일이 2개로 같다. 같으면 규칙(R3 · R4 · R5)이 한 곳에 남는 쪽을 고른다.
- 화면 값은 그대로다 — 계산식은 모델에 그대로 있고 데이터를 가져오는 방식만 바뀐다.
- 대신 상품 상세의 별점이 영향권에 들어오므로, 그 기능을 테스트로 지킨다(아래 3).
- 방법 A에서 `catalog/models.py`는 세 속성의 「가져온 값 쓰기」만 바꾼다. 모델의 필드 · 관계는 건드리지 않는다.

## 3. 고치면 어디까지 영향이 가나

### 바꿀 파일 · 건드리지 않을 파일

- 바꿀 파일(방법 A): `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일:
  - `templates/catalog/product_list.html` — 방법 A에서는 그대로 둔다
  - `catalog/shop_views.py` · `templates/catalog/product_detail.html` — 상세는 읽기만 한다
  - `catalog/context_processors.py` · `catalog/templatetags/` — 회원가 칸(문제 2)
  - `reservations/` — 픽업 예약(문제 3)
  - `catalog/seeding.py` · `reservations/seeding.py` · `bakery/diagnostics.py` · `harness/` · `docs/`

### 바꿀 코드를 쓰는 곳

| 바꿀 코드 | 쓰는 곳 | 근거 |
|---|---|---|
| `views.product_list` | 상품 목록(`/products/`, `?category=`) 한 곳 | `catalog/urls.py:9` |
| `Product.ingredient_names` | 상품 목록의 주요 재료 칸 한 곳 | `product_list.html:23` |
| `Product.stock_total` | 상품 목록의 재고 칸 한 곳 | `product_list.html:24` |
| `Product.rating_summary` | **상품 목록의 별점 칸 + 상품 상세의 리뷰 옆 평균 별점** | `product_list.html:27` · `product_detail.html:21` |

- `category_nav()`(`views.py:9`)는 홈 화면도 쓴다(`views.py:22`). 이번에 바꾸지 않는다.
- 상품 상세 뷰는 재료 · 재고 · 리뷰를 자기 쿼리로 가져오고(`shop_views.py:24-26`), 속성은 `rating_summary`만 쓴다.

### 함께 영향받는 화면

- 상품 상세 `/products/<slug>/` — 리뷰 제목 옆 평균 별점(`rating_summary`).
- 홈 · 회원가 · 장바구니 · 주문 · 픽업 예약은 바꿀 코드를 쓰지 않는다(검색으로 확인).

### 지킬 기능 후보

| 기능 | 체크리스트 `notes/keep-1.md`에 | 이유 |
|---|---|---|
| R1 판매 중지 상품 숨김 | 없음(예시 1줄뿐) | 뷰의 쿼리셋 줄을 바꾼다 |
| R2 종류 순서 · 가나다순 | 없음 | 같은 쿼리셋의 정렬 |
| R3 재료 3개까지 · 「외 N개」 | 없음 | 미리 가져온 재료로 계산하게 바뀐다 |
| R4 영업 매장 재고 합 · 「품절」 | 있음(예시, ★) | 미리 가져온 재고로 계산하게 바뀐다 |
| R5 숨김 리뷰 뺀 별점 · 반올림 | 없음 | 미리 가져온 리뷰로 계산하게 바뀐다 |
| R6 상품명 → 상세 링크 | 없음 | 같은 쿼리셋의 행 |
| R7 바뀐 재고 · 리뷰가 다음 요청에 보인다 | 없음 | 가져오기를 요청마다 하므로 지켜야 한다(제약 2의 이유) |
| **종류 열의 종류 이름** | 없음 → **새 기능** | `select_related`로 바뀐다 |
| **`?category=` 종류 필터** | 없음 → **새 기능** | 같은 쿼리셋에 이어 붙는 줄 |
| **상품 상세의 평균 별점** | 없음 → **새 기능** | 속성을 같이 쓴다 |

위 기능이 체크리스트에 없다. 모두 테스트로 지켜야 한다. 체크리스트에 한 줄씩 더해 주세요.
