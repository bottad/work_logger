import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from worklog import file_handling
from worklog.balance_calc import PAID_TIME_OFF, LogEntry
from worklog.year_calc import calculate_year
from worklog.year_settings import YearSettings

LAST_DAY = date(2026, 12, 31)
NEW_YEAR = date(2027, 1, 1)


class CarryoverTest(unittest.TestCase):
    """2026 only expects its last day, a Thursday, which stays 8 hours short."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data_dir = patch.object(file_handling, "DATA_DIR", Path(folder.name))
        data_dir.start()
        self.addCleanup(data_dir.stop)
        file_handling.save_settings(YearSettings(2026, LAST_DAY, 40, {LAST_DAY: 1}, 2))

    def save_next_year(self, **carryover):
        file_handling.save_settings(YearSettings(2027, NEW_YEAR, 40, {NEW_YEAR: 1}, 25))
        if carryover:
            path = file_handling.get_year_dir(2027) / "settings.toml"
            lines = "".join(f"{name} = {value}\n" for name, value in carryover.items())
            path.write_text(path.read_text() + lines)

    def test_balance_is_carried_over(self):
        self.save_next_year()
        work_log = calculate_year(2027, NEW_YEAR)
        self.assertEqual((work_log.carried_over_hours, work_log.holidays.remaining), (-8, 27))

    def test_later_corrections_change_the_carryover(self):
        self.save_next_year()
        file_handling.append_entry(LogEntry(LAST_DAY, PAID_TIME_OFF, day_amount=1.0))
        work_log = calculate_year(2027, NEW_YEAR)
        self.assertEqual((work_log.carried_over_hours, work_log.holidays.remaining), (0, 26))

    def test_settings_replace_the_carryover(self):
        self.save_next_year(hours=3, holidays=0)
        work_log = calculate_year(2027, NEW_YEAR)
        self.assertEqual((work_log.carried_over_hours, work_log.holidays.remaining), (3, 25))

    def test_first_year_has_no_carryover(self):
        self.assertEqual(calculate_year(2026, LAST_DAY).carried_over_hours, 0)


if __name__ == "__main__":
    unittest.main()
