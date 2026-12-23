"""Settings: change these to your needs."""

from datetime import date

START_DATE = date(2026, 3, 1)  # First day hours are expected (year, month, day)
TOTAL_HOLIDAYS = 21  # Total number of holiday days allowed per year
PENSUM = 42 * 0.9  # Weekly pensum in hours
WORKDAYS = 5  # Monday to Friday (5 workdays)
DAILY_WORK_HOURS = PENSUM / WORKDAYS
LONG_BREAK_MINUTES = 90  # The status warns about a possibly forgotten break after this time
