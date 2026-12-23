"""Loads the files of a year and calculates its work log, including what is carried over."""

from worklog.balance_calc import calculate_carryover, calculate_work_log
from worklog.file_handling import has_settings, load_settings, read_entries


def calculate_year(year, today):
    """Return the calculated work log of a year. The year before is loaded for the carryover."""
    settings = load_settings(year)
    last_year = calculate_year(year - 1, today) if has_settings(year - 1) else None
    carryover = calculate_carryover(settings.carryover, last_year)
    return calculate_work_log(read_entries(year), settings, carryover, today)
