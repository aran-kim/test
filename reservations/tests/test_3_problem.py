"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤 통과해야 한다.

번호(C1 · C2)는 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
맞다고 볼 값은 docs/rules-3.md의 RP1 · RP6 · 결정 테이블 E2 · E3 · E8 · E9로 계산했다(지금 화면 값을 베끼지 않는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료"


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), price=4350, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def prior(self, *items):
        Reservation.objects.all().delete()
        for pickup, quantity in items:
            Reservation.objects.create(store=self.store, product=self.product, quantity=quantity,
                                       pickup_at=at(pickup), created_at=at(NOW))

    def check(self, store, quantity, date, time, want):
        """want가 None이면 예약 완료(1건 · 알림 1건 늘어남), 글자면 그 안내로 거절(저장 그대로)."""
        before = saved_counts()
        with frozen_now(NOW):
            result = reserve(self.client, store, SLUG, quantity, date, time)
        after = saved_counts()
        if want is None:
            self.assertTrue(result["message"].startswith(DONE), f"받아야 하는데 「{result['message']}」")
            self.assertEqual(after["reservations"], before["reservations"] + 1)
            self.assertEqual(after["notifications"], before["notifications"] + 1)
        else:
            self.assertEqual(result["message"], want)
            self.assertEqual(after, before, "거절했는데 저장이 늘었다")

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_others_accepted(self):
        # 정답 데이터셋: E2 월요일 12-07 → 휴무 거절, E3 일요일 12-06 → 완료. 한 칸 넘은 값: 토요일 · 화요일은 받는다
        closed = "선택한 날(월요일)은 본점 휴무일입니다."
        rows = [("2026-12-07", closed), ("2026-12-06", None), ("2026-12-05", None), ("2026-12-08", None)]
        for date, want in rows:
            with self.subTest(날짜=date):
                self.prior()  # Given: 본점(월요일 휴무), 11:00, 2개, 그날 예약 없음
                # When · Then
                self.check(self.store, 2, date, "11:00", want)
        # Given: 일요일(6) 휴무인 다른 매장 — 요일 번호는 매장 설정(0=월 … 6=일)대로 읽어야 한다
        sunday_store = make_pickup_store("서초점", opens=8, closes=20, closed_weekday=6)
        closed_sunday = "선택한 날(일요일)은 서초점 휴무일입니다."
        # When · Then: 일요일 12-06은 거절, 월요일 12-07 · 토요일 12-05는 받는다
        for date, want in [("2026-12-06", closed_sunday), ("2026-12-07", None), ("2026-12-05", None)]:
            with self.subTest(일요일휴무매장=date):
                self.check(sunday_store, 2, date, "11:00", want)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        # 정답 데이터셋: E8 12-02 11:00에 10개 + 12:00에 3개 → 남은 수량 2개 거절, E9 12:00에 2개 → 완료
        # 한 칸 넘은 값: 다른 날 예약은 세지 않는다 · 아침(08:00 = UTC 전날)과 저녁 예약도 같은 날 합계다
        rows = [
            ("E8 11:00 10개 + 12:00 3개", [("2026-12-02 11:00", 10)], 3, msg_over(2)),
            ("E9 11:00 10개 + 12:00 2개", [("2026-12-02 11:00", 10)], 2, None),
            ("다른 날(12-03) 10개는 세지 않는다", [("2026-12-03 11:00", 10)], 10, None),
            ("08:00 5개 + 19:30 5개 + 12:00 3개", [("2026-12-02 08:00", 5), ("2026-12-02 19:30", 5)], 3, msg_over(2)),
            ("08:00 5개 + 19:30 5개 + 12:00 2개", [("2026-12-02 08:00", 5), ("2026-12-02 19:30", 5)], 2, None),
            ("서울 12-03 08:00(UTC 12-02) 10개는 12-02에 세지 않는다", [("2026-12-03 08:00", 10)], 10, None),
            ("서울 12-02 08:00(UTC 12-01) 10개는 12-02에 센다", [("2026-12-02 08:00", 10)], 3, msg_over(2)),
        ]
        for label, prior, quantity, want in rows:
            with self.subTest(경우=label):
                self.prior(*prior)  # Given: 한도 12, 먼저 있던 예약
                # When · Then: 12-02(수) 12:00에 이번 수량
                self.check(self.store, quantity, "2026-12-02", "12:00", want)
