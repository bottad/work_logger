"""Calculates worked, counted and expected hours, and the holiday balance."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import config

WORK = "WORK"
PAID_TIME_OFF = "PAID_TIME_OFF"
COMPENSATION = "COMPENSATION"
SICK_DAY = "SICK_DAY"
PUBLIC_HOLIDAY = "PUBLIC_HOLIDAY"


@dataclass(frozen=True)
class LogEntry:
    """One entry of the work log. Only work has a start and end, only leave a day amount."""
    date: date
    entry_type: str
    start: datetime | None = None
    end: datetime | None = None
    break_minutes: int = 0
    day_amount: float | None = None

    @property
    def worked_hours(self):
        if self.entry_type != WORK or self.start is None or self.end is None:
            return 0.0
        total_minutes = (self.end - self.start).total_seconds() / 60
        return max(0, total_minutes - self.break_minutes) / 60

    @property
    def leave_days(self):
        """The logged day amount. An entry without one counts as a full day."""
        return 1.0 if self.day_amount is None else self.day_amount


@dataclass(frozen=True)
class DayTotal:
    date: date
    entries: list[LogEntry]

    @property
    def worked(self):
        return sum(entry.worked_hours for entry in self.entries)

    @property
    def counted(self):
        """Worked hours plus the hours credited for leave."""
        credited = sum(
            config.DAILY_WORK_HOURS * entry.leave_days
            for entry in self.entries if entry.entry_type in (PAID_TIME_OFF, PUBLIC_HOLIDAY)
        )
        # A sick day fills up the day to the daily pensum instead of adding to the worked hours
        if any(entry.entry_type == SICK_DAY for entry in self.entries):
            return max(self.worked, config.DAILY_WORK_HOURS) + credited
        return self.worked + credited

    @property
    def break_minutes(self):
        return sum(entry.break_minutes for entry in self.entries if entry.entry_type == WORK)


@dataclass(frozen=True)
class WeekTotal:
    start: date
    days: list[DayTotal]
    expected: float

    @property
    def worked(self):
        return sum(day.worked for day in self.days)

    @property
    def counted(self):
        return sum(day.counted for day in self.days)

    @property
    def difference(self):
        return self.counted - self.expected


@dataclass(frozen=True)
class WorkLog:
    weeks: list[WeekTotal]
    planned: list[LogEntry]

    @property
    def worked(self):
        return sum(week.worked for week in self.weeks)

    @property
    def counted(self):
        return sum(week.counted for week in self.weeks)

    @property
    def difference(self):
        return sum(week.difference for week in self.weeks)

    @property
    def starts_too_early(self):
        """Whether there are entries before the first day hours are expected."""
        return any(day.date < config.START_DATE for week in self.weeks for day in week.days)


@dataclass(frozen=True)
class HolidayBalance:
    """Paid time off of one year in days. Planned days are after today."""
    year: int
    used: float
    planned: float

    @property
    def remaining(self):
        return config.TOTAL_HOLIDAYS - self.used - self.planned


def get_week_start(day):
    """Return the Monday of the week."""
    return day - timedelta(days=day.weekday())


def get_expected_hours(week_start, today, today_has_hours):
    """Return the pensum for a week, counting only the days from START_DATE up to today."""
    first_day = max(0, (config.START_DATE - week_start).days)
    days = config.WORKDAYS
    if week_start == get_week_start(today):
        days = min(today.weekday() + (1 if today_has_hours else 0), config.WORKDAYS)
    return config.DAILY_WORK_HOURS * max(0, days - first_day)


def calculate_work_log(entries, today):
    """Total the entries per day and week. Entries after today are planned and don't count yet."""
    entries_by_date = defaultdict(list)
    planned = []
    for entry in entries:
        if entry.date > today:
            planned.append(entry)
        else:
            entries_by_date[entry.date].append(entry)

    days = {day: DayTotal(day, day_entries) for day, day_entries in entries_by_date.items()}
    today_has_hours = today in days and days[today].counted > 0

    # Go through every week, so weeks without entries count as missing hours
    weeks = []
    week_start = get_week_start(min([config.START_DATE, *days]))
    while week_start <= today:
        week_dates = [week_start + timedelta(days=i) for i in range(7)]
        logged_days = [days[day] for day in week_dates if day in days]
        expected = get_expected_hours(week_start, today, today_has_hours)
        if logged_days or expected > 0:
            weeks.append(WeekTotal(week_start, logged_days, expected))
        week_start += timedelta(days=7)

    return WorkLog(weeks, planned)


def calculate_holiday_balance(entries, today):
    """Return the paid time off balance of the current year."""
    booked = [
        entry for entry in entries
        if entry.entry_type == PAID_TIME_OFF and entry.date.year == today.year
    ]
    return HolidayBalance(
        year=today.year,
        used=sum(entry.leave_days for entry in booked if entry.date <= today),
        planned=sum(entry.leave_days for entry in booked if entry.date > today),
    )
