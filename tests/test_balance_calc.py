import unittest
from datetime import date, datetime, timedelta

from worklog.balance_calc import (
    COMPENSATION, PAID_TIME_OFF, PUBLIC_HOLIDAY, SICK_DAY, WORK, Carryover, LogEntry,
    calculate_carryover, calculate_work_log
)
from worklog.year_settings import CarryoverRules, YearSettings

MONDAY = date(2026, 3, 2)
FRIDAY = MONDAY + timedelta(days=4)
SUNDAY = MONDAY + timedelta(days=6)


def work(day, hours, break_minutes=0):
    start = datetime(day.year, day.month, day.day, 8)
    return LogEntry(day, WORK, start, start + timedelta(hours=hours, minutes=break_minutes), break_minutes)


def leave(day, entry_type, day_amount=1.0):
    return LogEntry(day, entry_type, day_amount=day_amount)


def calculate(entries, today, carryover=Carryover(), **settings):
    """Calculate a year with 8 hours per day, starting on a Monday, unless the settings say otherwise."""
    defaults = {"year": 2026, "start_date": MONDAY, "weekly_hours": 40, "pensum": {MONDAY: 1}, "holidays": 20}
    return calculate_work_log(entries, YearSettings(**(defaults | settings)), carryover, today)


class CountedHoursTest(unittest.TestCase):
    def counted(self, *entries):
        return calculate(entries, MONDAY).counted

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


class ExpectedHoursTest(unittest.TestCase):
    def expected(self, entries, today, **settings):
        return sum(week.expected for week in calculate(entries, today, **settings).weeks)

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
        self.assertEqual(self.expected([], SUNDAY, start_date=MONDAY + timedelta(days=2)), 24)

    def test_entries_before_start_date_are_flagged(self):
        early = MONDAY - timedelta(days=3)
        self.assertTrue(calculate([work(early, 1)], MONDAY).starts_too_early)
        self.assertFalse(calculate([work(MONDAY, 1)], MONDAY).starts_too_early)

    def test_pensum_change_applies_from_its_date(self):
        pensum = {MONDAY: 1, MONDAY + timedelta(days=3): 0.5}
        self.assertEqual(self.expected([], SUNDAY, pensum=pensum), 3 * 8 + 2 * 4)

    def test_fewer_workdays_share_the_weekly_hours(self):
        self.assertEqual(self.expected([], MONDAY + timedelta(days=1), workdays=4), 10)

    def test_week_at_new_year_is_split_between_the_years(self):
        january = date(2027, 1, 3)
        last_week = calculate([], january).weeks[-1]
        first_week = calculate([], january, year=2027, start_date=date(2027, 1, 1)).weeks[0]
        self.assertEqual((last_week.start, last_week.expected), (date(2026, 12, 28), 4 * 8))
        self.assertEqual((first_week.start, first_week.expected), (date(2026, 12, 28), 1 * 8))


class RegularWeekTest(unittest.TestCase):
    def special_weeks(self, today, **settings):
        """Return the first days of all weeks that are not regular."""
        weeks = calculate([], today, **settings).weeks
        return [week.start for week in weeks if not week.is_regular]

    def test_current_week_is_regular(self):
        self.assertEqual(self.special_weeks(MONDAY + timedelta(days=2)), [])

    def test_start_during_the_week_is_special(self):
        self.assertEqual(self.special_weeks(SUNDAY, start_date=MONDAY + timedelta(days=2)), [MONDAY])

    def test_split_week_at_new_year_is_special(self):
        self.assertEqual(self.special_weeks(date(2026, 12, 31)), [date(2026, 12, 28)])
        january = {"year": 2027, "start_date": date(2027, 1, 1)}
        self.assertEqual(self.special_weeks(date(2027, 1, 20), **january), [date(2026, 12, 28)])

    def test_only_the_week_of_a_pensum_change_is_special(self):
        next_monday = MONDAY + timedelta(days=7)
        for change in (next_monday, next_monday + timedelta(days=2)):
            with self.subTest(change=change):
                pensum = {MONDAY: 1, change: 0.8}
                self.assertEqual(self.special_weeks(MONDAY + timedelta(days=20), pensum=pensum), [next_monday])


class PlannedLeaveTest(unittest.TestCase):
    def test_future_leave_does_not_change_the_balance(self):
        entries = [work(MONDAY, 9), leave(FRIDAY, PAID_TIME_OFF)]
        work_log = calculate(entries, MONDAY)
        self.assertEqual(work_log.difference, 1)
        self.assertEqual(work_log.planned, [entries[1]])


class HolidayBalanceTest(unittest.TestCase):
    def test_used_and_planned_days_reduce_remaining(self):
        entries = [leave(MONDAY, PAID_TIME_OFF), leave(FRIDAY, PAID_TIME_OFF, 0.5)]
        holidays = calculate(entries, MONDAY).holidays
        self.assertEqual((holidays.used, holidays.planned, holidays.remaining), (1, 0.5, 18.5))

    def test_other_leave_is_ignored(self):
        self.assertEqual(calculate([leave(MONDAY, PUBLIC_HOLIDAY)], MONDAY).holidays.remaining, 20)


class CarryoverTest(unittest.TestCase):
    def test_carryover_adds_to_the_balance(self):
        work_log = calculate([work(MONDAY, 9)], MONDAY, Carryover(hours=10, holidays=1.5))
        self.assertEqual((work_log.year_difference, work_log.difference), (1, 11))
        self.assertEqual(work_log.holidays.remaining, 21.5)

    def carry_over(self, hours=1, **rules):
        """Carry over from a year with 20 unused holidays and the given overtime."""
        last_year = calculate([work(MONDAY, 8 + hours)], MONDAY)
        return calculate_carryover(CarryoverRules(**rules), last_year)

    def test_everything_is_carried_over_by_default(self):
        self.assertEqual(self.carry_over(), Carryover(1, 20))

    def test_paid_out_hours_are_taken_off(self):
        self.assertEqual(self.carry_over(hours=5, paid_out_hours=2).hours, 3)

    def test_overtime_is_limited_after_the_payout(self):
        self.assertEqual(self.carry_over(hours=5, paid_out_hours=2, max_hours=4).hours, 3)
        self.assertEqual(self.carry_over(hours=5, paid_out_hours=2, max_hours=1).hours, 1)

    def test_missing_hours_are_not_limited(self):
        self.assertEqual(self.carry_over(hours=-3, max_hours=0).hours, -3)

    def test_holidays_are_limited(self):
        self.assertEqual(self.carry_over(max_holidays=5).holidays, 5)

    def test_own_values_replace_the_last_year(self):
        self.assertEqual(self.carry_over(holidays=0).holidays, 0)
        self.assertEqual(calculate_carryover(CarryoverRules(hours=10, holidays=2)), Carryover(10, 2))


if __name__ == "__main__":
    unittest.main()
