"""Start file of the work logger: the main menu."""

from datetime import datetime

from worklog import work_menu
from worklog.balance_calc import calculate_holiday_balance, calculate_work_log
from worklog.file_handler import ensure_log_file, load_session, read_entries
from worklog.leave_menu import log_leave
from worklog.log_view import print_work_log
from worklog.status_view import print_status
from worklog.user_input import clear_console

MENU = """
--- Live Commands ---
1.  Start Work
2.  Stop Work
3.  Start Break
4.  End Break

--- Manual Commands ---
5.  Manually Start Work
6.  Manually Stop Work
7.  Manually Start Break
8.  Manually End Break
9.  Manual Log for a Past Day
10. Log Leave (Compensation / Paid Time Off / Sick Day / Public Holiday)

--- View and Exit ---
11. View Work Log
12. Exit"""

SESSION_OPTIONS = {
    '1': work_menu.start_work,
    '2': work_menu.stop_work,
    '3': work_menu.start_break,
    '4': work_menu.end_break,
    '5': work_menu.manual_start_work,
    '6': work_menu.manual_stop_work,
    '7': work_menu.manual_start_break,
    '8': work_menu.manual_end_break,
}


def view_work_log():
    clear_console()
    today = datetime.now().date()
    try:
        entries = read_entries()
    except FileNotFoundError:
        print("No work log found. Start logging your hours first.")
    else:
        print_work_log(calculate_work_log(entries, today), calculate_holiday_balance(entries, today))

    input("\nPress Enter to return to the main menu...")
    clear_console()


def main_menu():
    clear_console()
    ensure_log_file()
    session = load_session()

    while True:
        print_status(session, datetime.now())
        print(MENU)
        choice = input("Enter your choice (Enter to refresh the status): ").strip()

        if choice == '':
            clear_console()
        elif choice in SESSION_OPTIONS:
            SESSION_OPTIONS[choice](session)
        elif choice == '9':
            work_menu.manual_log()
        elif choice == '10':
            log_leave()
        elif choice == '11':
            view_work_log()
        elif choice == '12':
            print("Exiting the program.")
            break
        else:
            print("Invalid option, please try again.")


if __name__ == "__main__":
    main_menu()
