"""Reads and writes the files in the data folder: settings and work log per year, and the running session."""

import csv
import json
import tomllib
from dataclasses import asdict, fields
from datetime import date, datetime, timedelta
from pathlib import Path

from worklog.balance_calc import WORK, LogEntry
from worklog.work_session import WorkSession
from worklog.year_settings import CarryoverRules, YearSettings

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOG_NAME = "work_hours.csv"
SETTINGS_NAME = "settings.toml"
SESSION_NAME = "work_state.json"

LOG_HEADER = ["date", "start", "end", "break_minutes", "entry_type", "day_amount"]
TIME_FORMAT = '%H:%M:%S'
SESSION_TIME_FORMAT = '%Y-%m-%d %H:%M:%S'


SETTINGS_TEMPLATE = """\
# Settings for {year}

start_date = {start_date}  # First day hours are expected
weekly_hours = {weekly_hours}  # Weekly hours at 100%
workdays = {workdays}  # Workdays per week, starting on Monday
holidays = {holidays}  # Paid holidays, without days carried over

# The pensum from 0 to 1, valid from each date on. Add a line for a change during the year.
[pensum]
{pensum}

# The balance and unused holidays of the last year are carried over automatically.
# Remove the "#" in front of an option to change that. The README explains them.
[carryover]
# paid_out_hours = 10  # Take off overtime that was paid out
# max_hours = 40       # Carry over at most this much overtime
# max_holidays = 5     # Carry over at most this many unused holidays
# hours = 10           # Carry over exactly this, whatever the last year says
# holidays = 2         # Carry over exactly this, whatever the last year says
"""


class SettingsError(Exception):
    """A settings file cannot be used."""


def get_year_dir(year):
    return DATA_DIR / str(year)


def has_settings(year):
    return (get_year_dir(year) / SETTINGS_NAME).exists()


def list_years():
    """Return all years with settings, oldest first."""
    return sorted(int(path.parent.name) for path in DATA_DIR.glob(f"[0-9][0-9][0-9][0-9]/{SETTINGS_NAME}"))


def load_settings(year):
    """Return the settings of a year. Raises SettingsError if they are missing or invalid."""
    path = get_year_dir(year) / SETTINGS_NAME
    try:
        values = tomllib.loads(path.read_text(encoding='utf-8'))
        settings = YearSettings(
            year=year,
            start_date=values["start_date"],
            weekly_hours=values["weekly_hours"],
            pensum={date.fromisoformat(day): pensum for day, pensum in values["pensum"].items()},
            holidays=values["holidays"],
            workdays=values.get("workdays", 5),
            carryover=parse_carryover(values.get("carryover", {})),
        )
        check_settings(settings)
    except KeyError as e:
        raise SettingsError(f"{path}: {e} is missing") from e
    except (OSError, ValueError, AttributeError) as e:
        raise SettingsError(f"{path}: {e}") from e
    return settings


def parse_carryover(options):
    names = [option.name for option in fields(CarryoverRules)]
    for name in options:
        if name not in names:
            raise ValueError(f"unknown option {name} in [carryover]. Use {', '.join(names)}")
    return CarryoverRules(**options)


def check_settings(settings):
    """Raise a ValueError if a setting cannot be right."""
    if type(settings.start_date) is not date:
        raise ValueError("start_date must be a date like 2026-03-01, without quotes")

    numbers = {
        "weekly_hours": settings.weekly_hours,
        "holidays": settings.holidays,
        **{name: value for name, value in asdict(settings.carryover).items() if value is not None},
    }
    for name, value in numbers.items():
        if type(value) not in (int, float):
            raise ValueError(f"{name} must be a number")

    for name in ("paid_out_hours", "max_hours", "max_holidays"):
        if numbers.get(name, 0) < 0:
            raise ValueError(f"{name} must not be negative")

    rules = settings.carryover
    if rules.hours is not None and (rules.paid_out_hours or rules.max_hours is not None):
        raise ValueError("hours in [carryover] cannot be combined with paid_out_hours or max_hours")
    if rules.holidays is not None and rules.max_holidays is not None:
        raise ValueError("holidays in [carryover] cannot be combined with max_holidays")

    if settings.workdays not in range(1, 8):
        raise ValueError("workdays must be a whole number from 1 to 7")
    if not settings.pensum:
        raise ValueError("[pensum] needs at least one line")
    for pensum in settings.pensum.values():
        if type(pensum) not in (int, float) or not 0 <= pensum <= 1:
            raise ValueError(f"the pensum must be from 0 to 1, for example 0.9 for 90%, not {pensum}")


def save_settings(settings):
    """Create the settings file of a year."""
    get_year_dir(settings.year).mkdir(parents=True, exist_ok=True)
    text = SETTINGS_TEMPLATE.format(
        year=settings.year,
        start_date=settings.start_date,
        weekly_hours=settings.weekly_hours,
        workdays=settings.workdays,
        holidays=settings.holidays,
        pensum="\n".join(f"{day} = {pensum}" for day, pensum in settings.pensum.items()),
    )
    (get_year_dir(settings.year) / SETTINGS_NAME).write_text(text, encoding='utf-8')


def add_entry(entry):
    """Add an entry to the work log of its year, keeping the file sorted by date."""
    new_row = [
        entry.date.strftime('%Y-%m-%d'),
        entry.start.strftime(TIME_FORMAT) if entry.start else "",
        entry.end.strftime(TIME_FORMAT) if entry.end else "",
        entry.break_minutes,
        entry.entry_type,
        "" if entry.day_amount is None else entry.day_amount,
    ]
    rows = [row for row in read_rows(entry.date.year) if row != LOG_HEADER]
    write_rows(entry.date.year, [LOG_HEADER, *sorted([*rows, new_row], key=get_sort_key)])


def get_sort_key(row):
    """Sort by date, then leave before work by start time. Invalid rows are kept at the end."""
    entry = parse_row(row)
    if entry is None:
        return date.max, datetime.min
    return entry.date, entry.start or datetime.min


def read_rows(year):
    """Return all rows of a work log, or none if nothing is logged yet."""
    path = get_year_dir(year) / LOG_NAME
    if not path.exists():
        return []

    with open(path, mode='r', newline='') as file:
        return [row for row in csv.reader(file) if row]


def write_rows(year, rows):
    path = get_year_dir(year) / LOG_NAME
    path.parent.mkdir(parents=True, exist_ok=True)

    # Replace the log only once the new one is complete, so an interruption cannot damage it
    new_path = path.with_suffix(".tmp")
    with open(new_path, mode='w', newline='') as file:
        csv.writer(file).writerows(rows)
    new_path.replace(path)


def read_entries(year):
    """Return all valid entries of a year, or none if nothing is logged yet."""
    entries = [parse_row(row) for row in read_rows(year)]
    return [entry for entry in entries if entry is not None]


def parse_row(row):
    """Return the entry of a row, or None for the header and invalid rows."""
    if len(row) < len(LOG_HEADER):
        return None

    try:
        day = datetime.strptime(row[0], '%Y-%m-%d').date()
        break_minutes = int(float(row[3]))
    except ValueError:
        return None

    try:
        day_amount = float(row[5])
    except ValueError:
        day_amount = None

    return LogEntry(
        date=day,
        entry_type=(row[4] or WORK).strip().upper(),
        start=parse_time(day, row[1]),
        end=parse_time(day, row[2]),
        break_minutes=break_minutes,
        day_amount=day_amount,
    )


def parse_time(day, text):
    """Return the time on the given day, or None if it is missing or invalid."""
    try:
        return datetime.combine(day, datetime.strptime(text, TIME_FORMAT).time())
    except ValueError:
        return None


def save_session(session):
    state = {
        "start_time": format_session_time(session.start),
        "break_start_time": format_session_time(session.break_start),
        "total_break_duration": session.finished_breaks.total_seconds(),
    }
    DATA_DIR.mkdir(exist_ok=True)
    with open(DATA_DIR / SESSION_NAME, 'w') as file:
        json.dump(state, file)


def load_session():
    """Return the saved session, or a new one if none is saved."""
    path = DATA_DIR / SESSION_NAME
    if not path.exists():
        return WorkSession()

    with open(path, 'r') as file:
        state = json.load(file)
    return WorkSession(
        start=parse_session_time(state["start_time"]),
        break_start=parse_session_time(state["break_start_time"]),
        finished_breaks=timedelta(seconds=state["total_break_duration"]),
    )


def delete_session():
    """Delete the saved session, if any."""
    (DATA_DIR / SESSION_NAME).unlink(missing_ok=True)


def format_session_time(moment):
    return moment.strftime(SESSION_TIME_FORMAT) if moment else None


def parse_session_time(text):
    return datetime.strptime(text, SESSION_TIME_FORMAT) if text else None
