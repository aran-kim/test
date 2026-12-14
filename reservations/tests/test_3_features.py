"""문제 3 픽업 예약 — 지킬 기능 회귀 테스트. 고치기 전에도 고친 뒤에도 통과해야 한다.

번호(OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO · ST)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
날짜는 화~토요일로 잡는다(월요일 · 일요일은 재현 테스트 C1이 맡는다). 맞다고 볼 값은 docs/rules-3.md 규칙으로 계산했다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), price=4350, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def prior(self, *items):
        """그날 먼저 있던 예약: (픽업 일시, 수량)들. 앞서 만든 예약은 지운다."""
        Reservation.objects.all().delete()
        for pickup, quantity in items:
            Reservation.objects.create(store=self.store, product=self.product, quantity=quantity,
                                       pickup_at=at(pickup), created_at=at(NOW))

    def ask(self, quantity, date, time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, date, time)

    def assertAccepted(self, quantity, date, time):
        before = saved_counts()
        result = self.ask(quantity, date, time)
        self.assertTrue(result["message"].startswith(DONE), f"받아야 하는데 「{result['message']}」")
        after = saved_counts()
        self.assertEqual(after["reservations"], before["reservations"] + 1)
        self.assertEqual(after["notifications"], before["notifications"] + 1)

    def assertRejected(self, quantity, date, time, text):
        before = saved_counts()
        result = self.ask(quantity, date, time)
        self.assertEqual(result["message"], text)
        self.assertEqual(saved_counts(), before, "거절했는데 저장이 늘었다")

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_reservation_is_saved_with_notification(self):
        # Given: 규칙을 모두 지키는 요청 — 수요일(12-02) 11:00, 2개, 그날 예약 없음(E1)
        # When: 예약한다
        result = self.ask(2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구 · 예약 1건(2개) · 알림 1건
        self.assertTrue(result["message"].startswith(DONE), result["message"])
        self.assertTrue(re.search(r"P\d{5}", result["message"]), "확인 번호가 없다")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        self.assertEqual(Reservation.objects.get().quantity, 2)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_opening_hours(self):
        # 정답 데이터셋: 19:30 · 08:00은 받고, 19:31 · 07:59는 안내(E4: 19:45도 거절)
        rows = [("19:30", None), ("19:31", MSG_HOURS), ("08:00", None), ("07:59", MSG_HOURS), ("19:45", MSG_HOURS)]
        for time, want in rows:
            with self.subTest(시각=time):
                self.prior()  # Given: 그날 예약 없음, 수요일 12-02, 1개
                # When · Then
                if want is None:
                    self.assertAccepted(1, "2026-12-02", time)
                else:
                    self.assertRejected(1, "2026-12-02", time, want)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_two_hours_after_now(self):
        # 정답 데이터셋: 지금 14:00 — 16:00(정확히 2시간 뒤)은 받고, 15:59는 안내(E5: 15:30도 거절)
        rows = [("16:00", None), ("15:59", MSG_LEAD), ("15:30", MSG_LEAD), ("16:01", None)]
        for time, want in rows:
            with self.subTest(시각=time):
                self.prior()  # Given: 오늘(12-01 화요일) 픽업, 그날 예약 없음
                # When · Then
                if want is None:
                    self.assertAccepted(1, "2026-12-01", time)
                else:
                    self.assertRejected(1, "2026-12-01", time, want)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # 정답 데이터셋: 7일째(12-08 화) 예약 완료 · 8일째(12-09 수) 안내(E6). 6일째(12-07은 월요일이라 12-06 대신 12-05 토)도 받는다
        rows = [("2026-12-08", None), ("2026-12-09", MSG_DAYS), ("2026-12-05", None)]
        for date, want in rows:
            with self.subTest(날짜=date):
                self.prior()  # Given: 그날 예약 없음, 11:00, 1개
                # When · Then
                if want is None:
                    self.assertAccepted(1, date, "11:00")
                else:
                    self.assertRejected(1, date, "11:00", want)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # 정답 데이터셋: 1개 · 10개 예약 완료, 0개 · 11개 안내(E7). 한도 12 안에서 10개 하나만 있는 날이라 한도는 걸리지 않는다
        rows = [(1, None), (10, None), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]
        for quantity, want in rows:
            with self.subTest(수량=quantity):
                self.prior()  # Given: 수요일 12-02 11:00, 그날 예약 없음
                # When · Then
                if want is None:
                    self.assertAccepted(quantity, "2026-12-02", "11:00")
                else:
                    self.assertRejected(quantity, "2026-12-02", "11:00", want)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_limit_shows_remaining(self):
        # 정답 데이터셋: 한도 12, 같은 시각(11:00)에 10개가 있을 때 2개는 완료, 3개는 「남은 수량 2개」.
        # 이 줄은 같은 시각이라 지금 코드도 통과한다(다른 시각 합계는 재현 테스트 C2가 맡는다)
        rows = [(2, None), (3, msg_over(2)), (1, None)]
        for quantity, want in rows:
            with self.subTest(수량=quantity):
                self.prior(("2026-12-02 11:00", 10))  # Given: 12-02 11:00에 이미 10개
                # When · Then
                if want is None:
                    self.assertAccepted(quantity, "2026-12-02", "11:00")
                else:
                    self.assertRejected(quantity, "2026-12-02", "11:00", want)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # 정답 데이터셋: 수량 11개 + 8일째 + 07:59 → 수량 안내 하나만. 아래 셋은 규칙의 우선순위(제약 1)로 더한 줄이다
        rows = [
            ("수량+날짜+시각", [], 11, "2026-12-09", "07:59", MSG_QUANTITY),
            ("날짜+시각", [], 1, "2026-12-09", "07:59", MSG_DAYS),
            ("영업시간+2시간(오늘 07:59)", [], 1, "2026-12-01", "07:59", MSG_HOURS),
            ("2시간+한도(오늘 15:00에 10개 + 3개)", [("2026-12-01 15:00", 10)], 3, "2026-12-01", "15:00", MSG_LEAD),
        ]
        for label, prior, quantity, date, time, want in rows:
            with self.subTest(경우=label):
                self.prior(*prior)  # Given
                before = saved_counts()
                # When
                result = self.ask(quantity, date, time)
                # Then: 안내 하나만, 저장 없음
                self.assertEqual(result["message"], want)
                self.assertEqual(saved_counts(), before)

    # 기능: 예약 현황 표의 합계 · 한도 · 「한도 초과」 표시 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_status_table_shows_total_limit_and_over(self):
        # Given: 12-02는 08:00에 2개 + 11:00에 10개 = 12개(한도 12, 딱 채움), 12-03은 11:00에 13개(한도 12, 한 칸 넘음)
        self.prior(("2026-12-02 08:00", 2), ("2026-12-02 11:00", 10), ("2026-12-03 11:00", 13))
        # When: 예약 화면을 연다(예약 현황 표는 같은 화면 아래에 있다)
        with frozen_now(NOW):
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        # Then: 날짜 · 매장 · 상품별 한 줄, 합계 · 한도 · 상태
        rows = {}
        for tr in re.findall(r"<tr>(.*?)</tr>", html, flags=re.S):
            cells = dict(re.findall(r'data-col="(\w+)"[^>]*>(.*?)</td>', tr, flags=re.S))
            if cells:
                rows[re.sub(r"\s+", " ", cells["date"]).strip()] = {k: re.sub(r"<[^>]+>|\s+", " ", v).strip() for k, v in cells.items()}
        self.assertEqual(set(rows), {"12-02(수)", "12-03(목)"})
        for date, total, state in [("12-02(수)", "12개", "정상"), ("12-03(목)", "13개", "한도 초과")]:
            with self.subTest(날짜=date):
                self.assertEqual(rows[date]["total"], total)
                self.assertEqual(rows[date]["limit"], "12개")
                self.assertEqual(rows[date]["product"], "호두 깜빠뉴")
                self.assertEqual(rows[date]["store"], "본점 (08:00~20:00, 월요일 휴무)")
                self.assertEqual(rows[date]["state"], state)
