import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from worklog import file_handling
from worklog.balance_calc import SICK_DAY, WORK, LogEntry
from worklog.work_session import WorkSession
from worklog.year_settings import CarryoverRules, YearSettings

DAY = date(2026, 3, 2)
NEXT_DAY = date(2026, 3, 3)
EIGHT = datetime(2026, 3, 2, 8)
NOON = datetime(2026, 3, 2, 12)


class FileHandlingTest(unittest.TestCase):
    """Uses a temporary folder instead of the data folder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data_dir = Path(folder.name)
        data_dir = patch.object(file_handling, "DATA_DIR", self.data_dir)
        data_dir.start()
        self.addCleanup(data_dir.stop)

    def write(self, name, text):
        path = self.data_dir / "2026" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)


class LogTest(FileHandlingTest):
    def test_entries_are_read_as_written(self):
        entries = [LogEntry(DAY, WORK, EIGHT, NOON, 30), LogEntry(NEXT_DAY, SICK_DAY, day_amount=1.0)]
        for entry in entries:
            file_handling.add_entry(entry)
        self.assertEqual(file_handling.read_entries(2026), entries)

    def test_log_file_format(self):
        file_handling.add_entry(LogEntry(DAY, WORK, EIGHT, NOON, 30))
        file_handling.add_entry(LogEntry(NEXT_DAY, SICK_DAY, day_amount=1.0))
        self.assertEqual((self.data_dir / "2026" / "work_hours.csv").read_text().splitlines(), [
            "date,start,end,break_minutes,entry_type,day_amount",
            "2026-03-02,08:00:00,12:00:00,30,WORK,",
            "2026-03-03,,,0,SICK_DAY,1.0",
        ])

    def test_invalid_rows_are_skipped(self):
        self.write("work_hours.csv", "no date,,,0,WORK,\ntoo,short\n2026-03-02,,,x,WORK,\n")
        self.assertEqual(file_handling.read_entries(2026), [])

    def test_entries_are_sorted_by_date_and_start(self):
        next_day = LogEntry(NEXT_DAY, SICK_DAY, day_amount=1.0)
        afternoon = LogEntry(DAY, WORK, NOON, NOON + timedelta(hours=1))
        morning = LogEntry(DAY, WORK, EIGHT, NOON)
        leave = LogEntry(DAY, SICK_DAY, day_amount=1.0)
        for entry in [next_day, afternoon, morning, leave]:
            file_handling.add_entry(entry)
        self.assertEqual(file_handling.read_entries(2026), [leave, morning, afternoon, next_day])

    def test_invalid_rows_are_kept_when_adding(self):
        self.write("work_hours.csv", "my note\n2026-03-03,,,0,SICK_DAY,1.0\n")
        file_handling.add_entry(LogEntry(DAY, SICK_DAY, day_amount=1.0))
        self.assertEqual((self.data_dir / "2026" / "work_hours.csv").read_text().splitlines(), [
            "date,start,end,break_minutes,entry_type,day_amount",
            "2026-03-02,,,0,SICK_DAY,1.0",
            "2026-03-03,,,0,SICK_DAY,1.0",
            "my note",
        ])

    def test_entries_are_stored_in_their_year(self):
        entry = LogEntry(date(2027, 1, 4), SICK_DAY, day_amount=1.0)
        file_handling.add_entry(entry)
        self.assertEqual(file_handling.read_entries(2026), [])
        self.assertEqual(file_handling.read_entries(2027), [entry])


class SettingsTest(FileHandlingTest):
    VALID = "start_date = 2026-03-01\nweekly_hours = 42\nholidays = 21\n[pensum]\n2026-03-01 = 0.9\n"

    def assert_invalid(self, text, message):
        self.write("settings.toml", text)
        with self.assertRaisesRegex(file_handling.SettingsError, message):
            file_handling.load_settings(2026)

    def test_settings_are_loaded_as_saved(self):
        settings = YearSettings(2026, date(2026, 3, 1), 42, {date(2026, 3, 1): 0.9}, 21)
        file_handling.save_settings(settings)
        self.assertEqual(file_handling.load_settings(2026), settings)
        self.assertEqual(file_handling.list_years(), [2026])

    def test_carryover_options_are_loaded(self):
        self.write("settings.toml", self.VALID + "[carryover]\npaid_out_hours = 10\nmax_holidays = 5\n")
        rules = file_handling.load_settings(2026).carryover
        self.assertEqual(rules, CarryoverRules(paid_out_hours=10, max_holidays=5))

    def test_invalid_carryover_options_are_explained(self):
        carryover = self.VALID + "[carryover]\n"
        self.assert_invalid(carryover + "max_hour = 5", "unknown option max_hour")
        self.assert_invalid(carryover + "max_hours = -5", "max_hours must not be negative")
        self.assert_invalid(carryover + 'max_hours = "5"', "max_hours must be a number")
        self.assert_invalid(carryover + "hours = 5\nmax_hours = 5", "cannot be combined")
        self.assert_invalid(carryover + "holidays = 5\nmax_holidays = 5", "cannot be combined")

    def test_invalid_settings_are_explained(self):
        self.assert_invalid(self.VALID.replace("holidays = 21", ""), "'holidays' is missing")
        self.assert_invalid(self.VALID.replace("0.9", "90"), "from 0 to 1")
        self.assert_invalid(self.VALID.replace("42", '"42"'), "weekly_hours must be a number")
        self.assert_invalid(self.VALID.replace("start_date = 2026-03-01", 'start_date = "2026-03-01"'), "must be a date")
        self.assert_invalid("not toml", "settings.toml")


class SessionTest(FileHandlingTest):
    def test_session_is_loaded_as_saved(self):
        session = WorkSession(EIGHT, NOON, timedelta(minutes=10))
        file_handling.save_session(session)
        self.assertEqual(file_handling.load_session(), session)

    def test_deleted_session_loads_as_new(self):
        file_handling.save_session(WorkSession(EIGHT))
        file_handling.delete_session()
        self.assertEqual(file_handling.load_session(), WorkSession())


if __name__ == "__main__":
    unittest.main()
