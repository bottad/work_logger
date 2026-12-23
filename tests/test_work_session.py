import unittest
from datetime import datetime, timedelta

from worklog.work_session import WorkSession

EIGHT = datetime(2026, 3, 2, 8)
NOON = datetime(2026, 3, 2, 12)
ONE = datetime(2026, 3, 2, 13)


class WorkSessionTest(unittest.TestCase):
    def test_open_break_is_not_worked(self):
        self.assertEqual(WorkSession(EIGHT, NOON).worked_hours(ONE), 4)

    def test_ended_break_is_added_to_finished_breaks(self):
        session = WorkSession(EIGHT, NOON, timedelta(minutes=10))
        session.end_break(ONE)
        self.assertEqual(session.break_minutes, 70)
        self.assertIsNone(session.break_start)

    def test_reset_clears_everything(self):
        session = WorkSession(EIGHT, NOON, timedelta(minutes=10))
        session.reset()
        self.assertEqual(session, WorkSession())


if __name__ == "__main__":
    unittest.main()
