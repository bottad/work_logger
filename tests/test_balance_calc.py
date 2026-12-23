import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch

import config
from worklog.balance_calc import (
    COMPENSATION, PAID_TIME_OFF, PUBLIC_HOLIDAY, SICK_DAY, WORK, LogEntry,
    calculate_holiday_balance, calculate_work_log
)

MONDAY = date(2026, 3, 2)
FRIDAY = MONDAY + timedelta(days=4)
SUNDAY = MONDAY + timedelta(days=6)


def work(day, hours, break_minutes=0):
    start = datetime(day.year, day.month, day.day, 8)
    return LogEntry(day, WORK, start, start + timedelta(hours=hours, minutes=break_minutes), break_minutes)


def leave(day, entry_type, day_amount=1.0):
    return LogEntry(day, entry_type, day_amount=day_amount)


class BalanceTest(unittest.TestCase):
    """Uses a pensum of 8 hours per day, starting on a Monday."""

    def setUp(self):
        settings = patch.multiple(
            config, START_DATE=MONDAY, PENSUM=40, DAILY_WORK_HOURS=8, WORKDAYS=5, TOTAL_HOLIDAYS=20
        )
        settings.start()
        self.addCleanup(settings.stop)


class CountedHoursTest(BalanceTest):
    def counted(self, *entries):
        return calculate_work_log(entries, MONDAY).counted

    def test_break_is_not_counted(self):
        self.assertEqual(self.counted(work(MONDAY, 8, break_minutes=45)), 8)

    def test_several_sessions_add_up(self):
        self.assertEqual(self.counted(work(MONDAY, 3), work(MONDAY, 2)), 5)

    def test_half_day_off_adds_to_work(self):
        self.assertEqual(self.counted(work(MONDAY, 3), leave(MONDAY, PAID_TIME_OFF, 0.5)), 7)

    def test_public_holiday_counts_as_full_day(self):
        self.assertEqual(self.counted(leave(MONDAY, PUBLIC_HOLIDAY)), 8)

    def test_compensation_counts_nothing(self):
        self.assertEqual(self.counted(leave(MONDAY, COMPENSATION)), 0)

    def test_sick_day_fills_up_to_daily_hours(self):
        self.assertEqual(self.counted(work(MONDAY, 3), leave(MONDAY, SICK_DAY)), 8)

    def test_sick_day_keeps_longer_work(self):
        self.assertEqual(self.counted(work(MONDAY, 9), leave(MONDAY, SICK_DAY)), 9)


class ExpectedHoursTest(BalanceTest):
    def expected(self, entries, today):
        return sum(week.expected for week in calculate_work_log(entries, today).weeks)

    def test_today_is_not_expected_before_it_has_hours(self):
        self.assertEqual(self.expected([work(MONDAY, 8)], MONDAY + timedelta(days=1)), 8)

    def test_today_is_expected_once_it_has_hours(self):
        self.assertEqual(self.expected([work(MONDAY, 1)], MONDAY), 8)

    def test_weekend_work_does_not_raise_expected_hours(self):
        self.assertEqual(self.expected([work(SUNDAY, 2)], SUNDAY), 40)

    def test_week_without_entries_is_expected(self):
        next_monday = MONDAY + timedelta(days=7)
        self.assertEqual(self.expected([work(next_monday, 8)], next_monday), 48)

    def test_nothing_is_expected_before_start_date(self):
        with patch.object(config, "START_DATE", MONDAY + timedelta(days=2)):
            self.assertEqual(self.expected([], SUNDAY), 24)

    def test_entries_before_start_date_are_flagged(self):
        early = MONDAY - timedelta(days=3)
        self.assertTrue(calculate_work_log([work(early, 1)], MONDAY).starts_too_early)
        self.assertFalse(calculate_work_log([work(MONDAY, 1)], MONDAY).starts_too_early)


class PlannedLeaveTest(BalanceTest):
    def test_future_leave_does_not_change_the_balance(self):
        entries = [work(MONDAY, 9), leave(FRIDAY, PAID_TIME_OFF)]
        work_log = calculate_work_log(entries, MONDAY)
        self.assertEqual(work_log.difference, 1)
        self.assertEqual(work_log.planned, [entries[1]])


class HolidayBalanceTest(BalanceTest):
    def test_used_and_planned_days_reduce_remaining(self):
        entries = [leave(MONDAY, PAID_TIME_OFF), leave(FRIDAY, PAID_TIME_OFF, 0.5)]
        holidays = calculate_holiday_balance(entries, MONDAY)
        self.assertEqual((holidays.used, holidays.planned, holidays.remaining), (1, 0.5, 18.5))

    def test_other_years_and_leave_types_are_ignored(self):
        entries = [leave(date(2027, 1, 4), PAID_TIME_OFF), leave(MONDAY, PUBLIC_HOLIDAY)]
        self.assertEqual(calculate_holiday_balance(entries, MONDAY).remaining, 20)


if __name__ == "__main__":
    unittest.main()
