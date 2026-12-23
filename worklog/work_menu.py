"""Menu options 1 to 9: work and breaks."""

from datetime import datetime

from worklog.balance_calc import WORK, LogEntry
from worklog.file_handling import append_entry, delete_session, has_settings, save_session
from worklog.status_view import format_since, print_status
from worklog.user_input import ask_time, clear_console


def start_work(session):
    if session.start is not None:
        print("You have already started work!")
        return

    session.start = datetime.now()
    print(f"Started working at {session.start.strftime('%Y-%m-%d %H:%M:%S')}")
    save_session(session)


def stop_work(session):
    if session.start is None:
        print("You haven't started work yet!")
        return

    end = datetime.now()
    if not close_open_break(session, end):
        return

    entry = create_work_entry(session.start, end, session.break_minutes)
    print(f"Stopped working at {end.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total time worked (excluding breaks): {entry.worked_hours:.2f} hours")
    log_session(session, entry)


def start_break(session):
    if session.break_start is not None:
        print("You are already on a break!")
        return

    session.break_start = datetime.now()
    print(f"Started break at {session.break_start.strftime('%Y-%m-%d %H:%M:%S')}")
    save_session(session)


def end_break(session):
    if session.break_start is None:
        print("You haven't started a break yet!")
        return

    end = datetime.now()
    duration = session.open_break(end)
    session.end_break(end)
    print(f"Ended break at {end.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total break time: {duration.total_seconds() / 60:.2f} minutes")
    save_session(session)


def manual_start_work(session):
    show_status(session)

    today = datetime.now().date()
    start = ask_time("Enter the start time (HH:MM, or Enter to cancel): ", today)
    if start is None:
        print("Cancelled.")
        return

    session.start = start
    save_session(session)
    print(f"Manual work started on {today} at {start.time()}.")


def manual_stop_work(session):
    show_status(session)

    if session.start is None:
        print("No work start entry found!")
        return

    # Use the day the session started, in case stopping was forgotten on an earlier day
    end = ask_time("Enter the end time (HH:MM, or Enter to cancel): ", session.start.date(), earliest=session.start)
    if end is None:
        print("Cancelled.")
        return
    if not close_open_break(session, end):
        return

    entry = create_work_entry(session.start, end, session.break_minutes)
    log_session(session, entry)
    print(f"Manual work ended at {end.time()}. Total hours worked: {entry.worked_hours:.2f}.")


def manual_start_break(session):
    show_status(session)

    day = session.start.date() if session.start else datetime.now().date()
    start = ask_time("Enter the start time for break (HH:MM, or Enter to cancel): ", day, earliest=session.start)
    if start is None:
        print("Cancelled.")
        return

    session.break_start = start
    save_session(session)
    print(f"Manual break started on {day} at {start.time()}.")


def manual_end_break(session):
    show_status(session)

    if session.break_start is None:
        print("No break start entry found!")
        return

    day = session.break_start.date()
    end = ask_time("Enter the end time for break (HH:MM, or Enter to cancel): ", day, earliest=session.break_start)
    if end is None:
        print("Cancelled.")
        return

    duration = session.open_break(end)
    session.end_break(end)
    save_session(session)
    print(f"Manual break ended on {day} at {end.time()}. "
          f"Break duration: {duration.total_seconds() / 60:.0f} minutes.")


def manual_log():
    """Log work for a past day."""
    clear_console()
    try:
        day = datetime.strptime(input("Enter the date for the work log (YYYY-MM-DD): "), '%Y-%m-%d').date()

        start = ask_time("Enter start time (HH:MM, or Enter to cancel): ", day)
        if start is None:
            print("Cancelled.")
            return

        end = ask_time("Enter end time (HH:MM, or Enter to cancel): ", day, earliest=start)
        if end is None:
            print("Cancelled.")
            return

        break_answer = input("Enter total break time in minutes (optional, press Enter to skip): ")
        break_minutes = max(0, int(break_answer)) if break_answer else 0
    except ValueError as e:
        print(f"Error: {e}. Please enter the date and times in the correct format.")
        return

    entry = create_work_entry(start, end, break_minutes)
    log_entry(entry)
    print(f"Manually logged {entry.worked_hours:.2f} hours for {entry.date}")


def show_status(session):
    clear_console()
    print_status(session, datetime.now())


def close_open_break(session, work_end):
    """Ask when a still running break ended and end it there.

    Returns False if the break started after work_end, so work cannot end there.
    """
    if session.break_start is None:
        return True

    since = format_since(session.break_start, datetime.now())
    if session.break_start > work_end:
        print(f"Your break started at {since}, after the end of work. Nothing was logged.")
        return False

    print(f"You are still on a break since {since}.")
    break_end = ask_time(
        "When did it end? (HH:MM, or Enter if it lasted until you stopped): ",
        session.break_start.date(), earliest=session.break_start, latest=work_end
    )
    session.end_break(break_end or work_end)
    return True


def create_work_entry(start, end, break_minutes):
    return LogEntry(start.date(), WORK, start, end, break_minutes)


def log_entry(entry):
    append_entry(entry)
    print(f"Work logged for {entry.date}")
    year = entry.date.year
    if year < datetime.now().year and not has_settings(year):
        print(f"WARNING: there are no settings for {year}, so this entry does not count anywhere.")


def log_session(session, entry):
    """Log the finished session and get ready for the next one."""
    log_entry(entry)
    session.reset()
    delete_session()
