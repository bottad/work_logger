"""The running work session. Saving it is up to the file handler."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class WorkSession:
    start: datetime | None = None
    break_start: datetime | None = None
    finished_breaks: timedelta = field(default_factory=timedelta)

    @property
    def break_minutes(self):
        """Finished breaks in whole minutes, as they are logged."""
        return max(0, round(self.finished_breaks.total_seconds() / 60))

    def open_break(self, now):
        """Return how long the current break has been running."""
        return now - self.break_start if self.break_start else timedelta()

    def total_breaks(self, now):
        return self.finished_breaks + self.open_break(now)

    def worked_hours(self, now):
        return max(0, (now - self.start - self.total_breaks(now)).total_seconds() / 3600)

    def end_break(self, end):
        self.finished_breaks += self.open_break(end)
        self.break_start = None

    def reset(self):
        self.start = None
        self.break_start = None
        self.finished_breaks = timedelta()
