"""Calculates worked, counted and expected hours, and the holiday balance of a year."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from worklog.year_settings import YearSettings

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
class Carryover:
    """What a year takes over from the year before."""
    hours: float = 0.0
    holidays: float = 0.0


@dataclass(frozen=True)
class DayTotal:
    date: date
    entries: list[LogEntry]
    daily_hours: float

    @property
    def worked(self):
        return sum(entry.worked_hours for entry in self.entries)

    @property
    def counted(self):
        """Worked hours plus the hours credited for leave."""
        credited = sum(
            self.daily_hours * entry.leave_days
            for entry in self.entries if entry.entry_type in (PAID_TIME_OFF, PUBLIC_HOLIDAY)
        )
        # A sick day fills up the day to the daily hours instead of adding to the worked hours
        if any(entry.entry_type == SICK_DAY for entry in self.entries):
            return max(self.worked, self.daily_hours) + credited
        return self.worked + credited

    @property
    def break_minutes(self):
        return sum(entry.break_minutes for entry in self.entries if entry.entry_type == WORK)


@dataclass(frozen=True)
class WeekTotal:
    """The days of a week that belong to the year of the work log."""
    start: date
    days: list[DayTotal]
    expected: float
    is_regular: bool  # Whether it is a full week without a pensum change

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
class HolidayBalance:
    """Paid time off of a year in days. Planned days are after today."""
    allowance: float
    carried_over: float
    used: float
    planned: float

    @property
    def total(self):
        return self.allowance + self.carried_over

    @property
    def remaining(self):
        return self.total - self.used - self.planned


@dataclass(frozen=True)
class WorkLog:
    """The calculated work log of a year."""
    settings: YearSettings
    weeks: list[WeekTotal]
    planned: list[LogEntry]
    holidays: HolidayBalance
    carried_over_hours: float

    @property
    def worked(self):
        return sum(week.worked for week in self.weeks)

    @property
    def counted(self):
        return sum(week.counted for week in self.weeks)

    @property
    def year_difference(self):
        """Difference from the expected hours, without the hours carried over."""
        return sum(week.difference for week in self.weeks)

    @property
    def difference(self):
        return self.carried_over_hours + self.year_difference

    @property
    def starts_too_early(self):
        """Whether there are entries before the first day hours are expected."""
        return any(day.date < self.settings.start_date for week in self.weeks for day in week.days)

    def count_leave_days(self, entry_type):
        """Return the days of a leave type up to today."""
        return sum(
            entry.leave_days
            for week in self.weeks for day in week.days for entry in day.entries
            if entry.entry_type == entry_type
        )


def calculate_carryover(rules, last_year=None):
    """Return what is carried over from the work log of the last year, if there is one."""
    hours = last_year.difference if last_year else 0.0
    holidays = last_year.holidays.remaining if last_year else 0.0

    if rules.hours is not None:
        hours = rules.hours
    else:
        hours = limit(hours - rules.paid_out_hours, rules.max_hours)

    if rules.holidays is not None:
        holidays = rules.holidays
    else:
        holidays = limit(holidays, rules.max_holidays)

    return Carryover(hours, holidays)


def limit(value, maximum):
    return value if maximum is None else min(value, maximum)


def calculate_work_log(entries, settings, carryover, today):
    """Total the entries of a year per day and week. Entries after today don't count yet."""
    entries_by_date = defaultdict(list)
    planned = []
    for entry in entries:
        if entry.date > today:
            planned.append(entry)
        else:
            entries_by_date[entry.date].append(entry)

    days = {
        day: DayTotal(day, day_entries, settings.get_daily_hours(day))
        for day, day_entries in entries_by_date.items()
    }
    return WorkLog(
        settings=settings,
        weeks=calculate_weeks(days, settings, today),
        planned=planned,
        holidays=calculate_holidays(entries, settings, carryover, today),
        carried_over_hours=carryover.hours,
    )


def calculate_weeks(days, settings, today):
    """Total every week of the year up to today, so weeks without entries count as missing hours."""
    # Today is only expected once it has hours
    today_has_hours = today in days and days[today].counted > 0
    last_expected = today if today_has_hours else today - timedelta(days=1)

    weeks = []
    first_day = date(settings.year, 1, 1)
    week_start = first_day - timedelta(days=first_day.weekday())
    while week_start <= min(today, date(settings.year, 12, 31)):
        week_dates = [week_start + timedelta(days=i) for i in range(7)]
        year_dates = [day for day in week_dates if day.year == settings.year]
        logged_days = [days[day] for day in year_dates if day in days]
        expected = sum(
            settings.get_daily_hours(day)
            for day in year_dates if settings.is_workday(day) and day <= last_expected
        )
        if logged_days or expected > 0:
            weeks.append(WeekTotal(week_start, logged_days, expected, is_regular_week(week_start, settings)))
        week_start += timedelta(days=7)
    return weeks


def is_regular_week(week_start, settings):
    """Return whether the whole week expects the same hours as a full week at the pensum before it."""
    week_dates = [week_start + timedelta(days=i) for i in range(7)]
    whole_week = sum(
        settings.get_daily_hours(day)
        for day in week_dates if day.year == settings.year and settings.is_workday(day)
    )
    usual_pensum = settings.get_pensum(week_start - timedelta(days=1))
    return abs(whole_week - settings.weekly_hours * usual_pensum) < 0.005


def calculate_holidays(entries, settings, carryover, today):
    booked = [entry for entry in entries if entry.entry_type == PAID_TIME_OFF]
    return HolidayBalance(
        allowance=settings.holidays,
        carried_over=carryover.holidays,
        used=sum(entry.leave_days for entry in booked if entry.date <= today),
        planned=sum(entry.leave_days for entry in booked if entry.date > today),
    )
