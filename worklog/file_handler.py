"""Reads and writes the files in the data folder: the work log and the running session."""

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from worklog.balance_calc import WORK, LogEntry
from worklog.work_session import WorkSession

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOG_FILE = DATA_DIR / "work_hours.csv"
SESSION_FILE = DATA_DIR / "work_state.json"

LOG_HEADER = ["date", "start", "end", "break_minutes", "entry_type", "day_amount"]
TIME_FORMAT = '%H:%M:%S'
SESSION_TIME_FORMAT = '%Y-%m-%d %H:%M:%S'


def ensure_log_file():
    """Create the work log with its header if it does not exist or is empty."""
    if not LOG_FILE.exists() or LOG_FILE.stat().st_size == 0:
        with open(LOG_FILE, mode='w', newline='') as file:
            csv.writer(file).writerow(LOG_HEADER)


def append_entry(entry):
    """Add an entry to the end of the work log."""
    ensure_log_file()
    with open(LOG_FILE, mode='a', newline='') as file:
        csv.writer(file).writerow([
            entry.date.strftime('%Y-%m-%d'),
            entry.start.strftime(TIME_FORMAT) if entry.start else "",
            entry.end.strftime(TIME_FORMAT) if entry.end else "",
            entry.break_minutes,
            entry.entry_type,
            "" if entry.day_amount is None else entry.day_amount,
        ])


def read_entries():
    """Return all valid entries of the work log. Raises FileNotFoundError if there is none."""
    with open(LOG_FILE, mode='r', newline='') as file:
        entries = [parse_row(row) for row in csv.reader(file)]
    return [entry for entry in entries if entry is not None]


def parse_row(row):
    """Return the entry of a row, or None for the header and invalid rows."""
    if len(row) < len(LOG_HEADER):
        return None

    try:
        date = datetime.strptime(row[0], '%Y-%m-%d').date()
        break_minutes = int(float(row[3]))
    except ValueError:
        return None

    try:
        day_amount = float(row[5])
    except ValueError:
        day_amount = None

    return LogEntry(
        date=date,
        entry_type=(row[4] or WORK).strip().upper(),
        start=parse_time(date, row[1]),
        end=parse_time(date, row[2]),
        break_minutes=break_minutes,
        day_amount=day_amount,
    )


def parse_time(date, text):
    """Return the time on the given date, or None if it is missing or invalid."""
    try:
        return datetime.combine(date, datetime.strptime(text, TIME_FORMAT).time())
    except ValueError:
        return None


def save_session(session):
    state = {
        "start_time": format_session_time(session.start),
        "break_start_time": format_session_time(session.break_start),
        "total_break_duration": session.finished_breaks.total_seconds(),
    }
    with open(SESSION_FILE, 'w') as file:
        json.dump(state, file)


def load_session():
    """Return the saved session, or a new one if none is saved."""
    if not SESSION_FILE.exists():
        return WorkSession()

    with open(SESSION_FILE, 'r') as file:
        state = json.load(file)
    return WorkSession(
        start=parse_session_time(state["start_time"]),
        break_start=parse_session_time(state["break_start_time"]),
        finished_breaks=timedelta(seconds=state["total_break_duration"]),
    )


def delete_session():
    """Delete the saved session, if any."""
    SESSION_FILE.unlink(missing_ok=True)


def format_session_time(moment):
    return moment.strftime(SESSION_TIME_FORMAT) if moment else None


def parse_session_time(text):
    return datetime.strptime(text, SESSION_TIME_FORMAT) if text else None
