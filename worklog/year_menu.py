"""Menu options 11 and 12: view the work log of a year. Also sets up new years."""

from datetime import date, datetime

from worklog.file_handling import has_settings, list_years, load_settings, read_entries, save_settings
from worklog.log_view import print_work_log
from worklog.user_input import ask_date, ask_number, clear_console
from worklog.year_calc import calculate_year
from worklog.year_settings import YearSettings


def view_current_year():
    today = datetime.now().date()
    show_work_log(calculate_year(today.year, today), read_entries(today.year + 1))


def view_past_year():
    today = datetime.now().date()
    years = [str(year) for year in list_years() if year < today.year]
    if not years:
        print("There are no past years yet.")
        return

    choice = input(f"Which year? ({', '.join(years)}, or Enter to cancel): ").strip()
    if not choice:
        print("Cancelled.")
    elif choice not in years:
        print(f"There is no work log for {choice}.")
    else:
        show_work_log(calculate_year(int(choice), today))


def show_work_log(work_log, next_year_entries=()):
    clear_console()
    print_work_log(work_log, next_year_entries)
    input("\nPress Enter to return to the main menu...")
    clear_console()


def ensure_settings(year):
    """Ask for the settings of a year if there are none. The last settings are the defaults."""
    if has_settings(year):
        return

    print(f"\n--- Settings for {year} ---")
    earlier_years = [other for other in list_years() if other < year]
    if earlier_years:
        last = load_settings(earlier_years[-1])
        start_date = date(year, 1, 1)
    else:
        last = YearSettings(year, date(year, 1, 1), weekly_hours=42, pensum={date(year, 1, 1): 1}, holidays=25)
        start_date = None
        while start_date is None:
            start_date = ask_date("First day hours are expected (YYYY-MM-DD): ")

    weekly_hours = ask_number("Weekly hours at 100%", last.weekly_hours, maximum=168)
    pensum = ask_number("Pensum from 0 to 1, for example 0.9 for 90%", last.pensum[max(last.pensum)], maximum=1)
    holidays = ask_number("Paid holidays, without days carried over", last.holidays, maximum=366)

    save_settings(YearSettings(
        year, start_date, weekly_hours, {start_date: pensum}, holidays, workdays=last.workdays
    ))
    print(f"Saved. You can change them in data/{year}/settings.toml.")
