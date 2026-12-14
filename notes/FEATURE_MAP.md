# 기능 · 코드 · 테스트 매핑 (FEATURE_MAP)

고친 파일에서 다시 돌릴 테스트를 바로 찾는 표다. 한 행 = 기능 하나. ID 규칙은 CLAUDE.md 「이름 규칙」의 「ID 규칙」을 따른다.

- 쓰는 사람: 메인 대화가 두 담당의 보고를 받아 한 번에 적는다(CLAUDE.md 「공통 규칙」). 담당은 이 파일을 쓰지 않는다.
- 코드 칸: `파일:함수`. 모든 화면이 실행하는 코드에는 `(공용)`을 붙인다. 템플릿은 함수가 없어 파일만 적는다.
- 테스트 칸: `테스트 ID → 테스트 이름`. 여러 개면 `<br>`로 잇는다. 테스트 전 기능은 비워 둔다(ID 검사가 건너뛴다).
- 검증 기준 번호: 검증 기준(`harness/CONTRACT-N.md`)의 번호. 검사 도구가 읽는 번호이므로 ID와 따로 둔다.
- 문제 1의 테스트는 베이스라인 커밋(`baseline-1`) 뒤라 테스트 주석에 ID를 달지 않는다. 이 표의 이름으로만 잇는다. ID 주석은 문제 2 · 3부터 붙인다.
- 문제 2 · 3의 기능은 3단계(기능 중심 테스트)에서 행을 더한다.

## 문제 1 — 상품 목록 (`harness/CONTRACT-1.md`)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list`<br>`catalog/urls.py:urlpatterns` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_sorted_by_category_order_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` (공용)<br>`templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_max_three_then_rest | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` (공용)<br>`templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_stock_sums_open_stores_only<br>T-CATALOG-004-FUNC-002 → test_r4_soldout_boundary | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` (공용)<br>`templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_rating_excludes_hidden_and_rounds_half_up | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_on_next_request | R7 |
| F-CATALOG-008 | 상품 목록의 종류 칸에 그 상품의 종류 이름이 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → test_c1_category_column_shows_category_name | C1 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 판매 중인 상품만 보이고, 종류 이름 옆 숫자는 판매 중인 상품 수다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → test_c2_category_filter_shows_only_that_category | C2 |
| F-CATALOG-010 | 상품 상세의 리뷰 제목 옆에 숨김 리뷰를 뺀 평균 별점과 리뷰 수가 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` (공용)<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html` | T-CATALOG-010-FUNC-001 → test_d1_detail_rating_matches_rule | D1 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list`<br>`catalog/models.py:list_prefetches` (공용) | T-CATALOG-011-REG-001 → test_g1_query_count_does_not_grow_with_products | G1 |

## 문제 2 — 골드 회원 금액 (`harness/CONTRACT-2.md`)

2단계(원인 분석)에서 기능 · 코드 칸을 채웠다. 테스트 칸은 3단계에 채운다. 코드 칸은 추천 방법 A(고친 뒤 모양)를 기준으로 한다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:product_detail`<br>`catalog/templatetags/member.py:member_price` (공용) | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_everywhere<br>T-PRICING-001-FUNC-002 → test_p1_basic_quantity_three_amounts_and_no_banner | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` (공용)<br>`catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create` | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_ten_won<br>T-PRICING-002-FUNC-002 → test_p2_cart_unit_for_prices_without_half_up_tail | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create` | T-PRICING-003-FUNC-001 → test_p3_line_amount_is_unit_times_quantity<br>T-PRICING-003-FUNC-002 → test_p3_total_is_sum_of_lines | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html` (공용)<br>`catalog/templatetags/member.py` (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:product_detail` | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_member_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/templatetags/member.py:member_price` (공용)<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:product_detail`<br>`templates/partials/header_extra.html` (공용) | T-PRICING-006-REG-001 → test_g1_setting_change_reaches_all_five_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 | `catalog/templatetags/member.py` (공용)<br>`catalog/shop_views.py`<br>`templates/partials/header_extra.html` (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_from_one_setting_without_hardcoding | G2 |
| F-PRICING-008 | (새 기능) 상품 목록의 골드 회원가 칸에 회원가가 보인다 | `catalog/templatetags/member.py:member_price` (공용)<br>`templates/catalog/product_list.html` | T-PRICING-008-FUNC-001 → test_p2_list_column_shows_member_price_for_gold_only | |
| F-PRICING-009 | (새 기능) 주문 완료 화면에 저장된 줄 단가 · 줄 금액 · 주문 금액이 보인다 | `catalog/shop_views.py:order_create`<br>`catalog/shop_views.py:order_complete`<br>`templates/catalog/order_complete.html` | T-PRICING-009-FUNC-001 → test_p3_order_complete_shows_saved_amounts | |

- `header_extra.html`이 (공용)인 근거: `templates/base.html:57`이 모든 화면에 넣고, 픽업 예약 화면(`templates/reservations/new.html` · `done.html`)도 `base.html`을 확장한다.
- `member.py`가 (공용)인 근거: 지금은 목록(`product_list.html:22`)만 쓰지만, 방법 A는 배너(`header_extra.html`)가 이 모듈의 태그를 쓰게 하므로 고친 뒤에는 모든 화면이 실행한다.

## 문제 3 — 픽업 예약 (`harness/CONTRACT-3.md`)

2단계(원인 분석)에서 기능 · 코드 칸을 채웠다. 테스트 칸은 3단계에 채운다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`<br>`reservations/urls.py:urlpatterns` | T-PICKUP-001-FUNC-001 → test_ok_accepted_reservation_is_saved_with_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_opening_hours | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_pickup_two_hours_after_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_limit_shows_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` (51-52줄) | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_others_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` (63-70줄) | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day | C2 |
| F-PICKUP-010 | (새 기능) 예약 현황 표에 날짜 · 매장 · 상품별 예약 합계와 하루 한도가 보이고, 합계가 한도를 넘으면 「한도 초과」가 보인다 | `reservations/status.py:daily_status`<br>`templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → test_st_status_table_shows_total_limit_and_over | ST |

- (공용) 코드는 없다: `reservation_new`는 `reservations/urls.py:8` 한 곳에서만 쓰인다. 다만 F-PICKUP-001~009가 모두 `reservation_new` 한 함수 안에 있어서, `reservations/views.py`가 바뀌면 이 아홉 기능의 테스트를 모두 돌린다.
