import io
import unittest
from contextlib import redirect_stdout
from datetime import date
from types import SimpleNamespace

from worklog.balance_calc import WeekTotal
from worklog.log_view import format_hours, print_week


class CountedHoursTest(unittest.TestCase):
    def test_counted_hours_are_hidden_if_equal(self):
        self.assertEqual(format_hours(SimpleNamespace(worked=8, counted=8)), "worked: 8.00h")

    def test_counted_hours_are_shown_if_different(self):
        self.assertEqual(format_hours(SimpleNamespace(worked=8, counted=12)), "worked: 8.00h, counted: 12.00h")


class ExpectedHoursTest(unittest.TestCase):
    def print_week(self, is_regular):
        output = io.StringIO()
        with redirect_stdout(output):
            print_week(WeekTotal(date(2026, 3, 2), [], 16, is_regular))
        return output.getvalue()

    def test_regular_week_hides_expected_hours(self):
        self.assertNotIn("expected", self.print_week(is_regular=True))

    def test_special_week_shows_expected_hours(self):
        self.assertIn("expected: 16.00h", self.print_week(is_regular=False))


if __name__ == "__main__":
    unittest.main()
