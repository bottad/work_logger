"""Start file of the work logger: the main menu."""

from datetime import datetime

from worklog import work_menu
from worklog.file_handling import SettingsError, load_session
from worklog.leave_menu import log_leave
from worklog.status_view import print_status
from worklog.user_input import clear_console
from worklog.year_menu import ensure_settings, view_current_year, view_past_year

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
12. View Past Year
13. Exit"""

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


def main_menu():
    clear_console()
    session = load_session()

    while True:
        ensure_settings(datetime.now().year)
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
            view_current_year()
        elif choice == '12':
            view_past_year()
        elif choice == '13':
            print("Exiting the program.")
            break
        else:
            print("Invalid option, please try again.")


if __name__ == "__main__":
    try:
        main_menu()
    except SettingsError as e:
        print(f"Please correct your settings. {e}")
