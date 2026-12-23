"""Menu option 10: leave."""

from datetime import datetime

from worklog.balance_calc import (
    COMPENSATION, PAID_TIME_OFF, PUBLIC_HOLIDAY, SICK_DAY, LogEntry, calculate_holiday_balance
)
from worklog.file_handler import append_entry, ensure_log_file, read_entries
from worklog.log_view import format_day_amount
from worklog.user_input import ask_date, ask_day_amount, clear_console


def log_leave():
    clear_console()
    print("\n--- Leave Logging ---")
    print("1. Compensation (full/half day)")
    print("2. Paid Time Off (full/half day)")
    print("3. Sick Day (full day)")
    print("4. Public Holiday (full/half day)")

    options = {
        '1': log_compensation,
        '2': log_paid_time_off,
        '3': log_sick_day,
        '4': log_public_holiday,
    }
    option = options.get(input("Choose leave type: ").strip())
    if option is None:
        print("Invalid leave option, please try again.")
        return

    clear_console()
    option()


def log_compensation():
    day_amount = ask_day_amount()
    date = ask_date("Enter the date for the compensation day (YYYY-MM-DD): ")
    if date is None:
        return

    append_leave(date, COMPENSATION, day_amount)
    print(f"Compensation ({format_day_amount(day_amount)}) logged for {date}.")


def log_paid_time_off():
    day_amount = ask_day_amount()
    date = ask_date("Enter the date for paid time off (YYYY-MM-DD): ")
    if date is None:
        return

    ensure_log_file()
    today = datetime.now().date()
    is_current_year = date.year == today.year
    if is_current_year and day_amount > calculate_holiday_balance(read_entries(), today).remaining:
        print("You do not have enough paid time off remaining for this entry.")
        return

    append_leave(date, PAID_TIME_OFF, day_amount)
    holidays = calculate_holiday_balance(read_entries(), today)
    print(f"Paid time off ({format_day_amount(day_amount)}) logged for {date}. "
          f"You have {holidays.remaining:.1f} days remaining in {holidays.year}.")
    if not is_current_year:
        print("This entry is outside the current year and does not affect the current-year balance.")


def log_sick_day():
    date = ask_date("Enter the date for the sick day (YYYY-MM-DD): ")
    if date is None:
        return

    append_leave(date, SICK_DAY, 1.0)
    print(f"Sick day logged for {date}.")


def log_public_holiday():
    day_amount = ask_day_amount()
    date = ask_date("Enter the date for the public holiday (YYYY-MM-DD): ")
    if date is None:
        return

    append_leave(date, PUBLIC_HOLIDAY, day_amount)
    print(f"Public holiday ({format_day_amount(day_amount)}) logged for {date}. Paid time off balance unchanged.")


def append_leave(date, entry_type, day_amount):
    append_entry(LogEntry(date, entry_type, day_amount=day_amount))
    print(f"Work logged for {date}")
