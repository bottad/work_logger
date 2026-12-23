import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from worklog import file_handler
from worklog.balance_calc import SICK_DAY, WORK, LogEntry
from worklog.work_session import WorkSession

DAY = date(2026, 3, 2)
EIGHT = datetime(2026, 3, 2, 8)
NOON = datetime(2026, 3, 2, 12)


class FileHandlerTest(unittest.TestCase):
    """Uses a temporary folder instead of the data folder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.log_file = Path(folder.name) / "log.csv"
        files = patch.multiple(
            file_handler, LOG_FILE=self.log_file, SESSION_FILE=Path(folder.name) / "session.json"
        )
        files.start()
        self.addCleanup(files.stop)

    def test_entries_are_read_as_written(self):
        entries = [LogEntry(DAY, WORK, EIGHT, NOON, 30), LogEntry(DAY, SICK_DAY, day_amount=1.0)]
        for entry in entries:
            file_handler.append_entry(entry)
        self.assertEqual(file_handler.read_entries(), entries)

    def test_log_file_format(self):
        file_handler.append_entry(LogEntry(DAY, WORK, EIGHT, NOON, 30))
        file_handler.append_entry(LogEntry(DAY, SICK_DAY, day_amount=1.0))
        self.assertEqual(self.log_file.read_text().splitlines(), [
            "date,start,end,break_minutes,entry_type,day_amount",
            "2026-03-02,08:00:00,12:00:00,30,WORK,",
            "2026-03-02,,,0,SICK_DAY,1.0",
        ])

    def test_invalid_rows_are_skipped(self):
        self.log_file.write_text("no date,,,0,WORK,\ntoo,short\n2026-03-02,,,x,WORK,\n")
        self.assertEqual(file_handler.read_entries(), [])

    def test_session_is_loaded_as_saved(self):
        session = WorkSession(EIGHT, NOON, timedelta(minutes=10))
        file_handler.save_session(session)
        self.assertEqual(file_handler.load_session(), session)

    def test_deleted_session_loads_as_new(self):
        file_handler.save_session(WorkSession(EIGHT))
        file_handler.delete_session()
        self.assertEqual(file_handler.load_session(), WorkSession())


if __name__ == "__main__":
    unittest.main()
