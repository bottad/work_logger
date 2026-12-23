"""The settings of one year."""

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class CarryoverRules:
    """How the balance of the last year is carried over. By default, all of it is."""
    hours: float | None = None  # Replaces the hours of the last year
    paid_out_hours: float = 0  # Taken off the hours of the last year
    max_hours: float | None = None  # The most overtime to carry over
    holidays: float | None = None  # Replaces the unused holidays of the last year
    max_holidays: float | None = None  # The most unused holidays to carry over


@dataclass(frozen=True)
class YearSettings:
    year: int
    start_date: date  # First day hours are expected
    weekly_hours: float  # Weekly hours at a pensum of 1
    pensum: dict[date, float]  # The pensum valid from each date on
    holidays: float  # Paid holidays, without days carried over
    workdays: int = 5  # Workdays per week, starting on Monday
    carryover: CarryoverRules = field(default_factory=CarryoverRules)

    def get_pensum(self, day):
        """Return the pensum valid on a day. Days before the first date use the first pensum."""
        valid_from = [start for start in self.pensum if start <= day]
        return self.pensum[max(valid_from) if valid_from else min(self.pensum)]

    def get_daily_hours(self, day):
        """Return the hours of a full workday."""
        return self.weekly_hours * self.get_pensum(day) / self.workdays

    def is_workday(self, day):
        return day >= self.start_date and day.weekday() < self.workdays
