import csv
import json
from datetime import datetime, timedelta
import os
import platform
from collections import defaultdict
from pathlib import Path

# CHANGE TO YOUR NEEDS
TOTAL_HOLIDAYS = 21  # Total number of holiday days allowed
PENSUM = 42 * 0.9  # Weekly pensum in hours
WORKDAYS = 5  # Monday to Friday (5 workdays)
DAILY_WORK_HOURS = PENSUM / WORKDAYS
LONG_BREAK_MINUTES = 90  # The status warns about a possibly forgotten break after this time

#######################################
# DO NOT CHANGE ANITHING BEYOND HERE! #
#######################################

BASE_DIR = Path(__file__).resolve().parent

# Filepaths
FILE_NAME = BASE_DIR / "data" / "work_hours.csv"
STATE_FILE = BASE_DIR / "data" / "work_state.json"
CSV_HEADER = ["date", "start", "end", "break_minutes", "entry_type", "day_amount"]

# Global variables to store times
start_time = None
break_start_time = None
total_break_duration = timedelta()

# Function that clears the console for cleaner seperation of the main menu and the log display
def clear_console():
    # Check the OS type and clear the console accordingly
    if platform.system() == 'Windows':
        os.system('cls')
    else:
        os.system('clear')

# Function to save current state to a file
def save_state():
    global start_time, break_start_time, total_break_duration
    state = {
        "start_time": start_time.strftime('%Y-%m-%d %H:%M:%S') if start_time else None,
        "break_start_time": break_start_time.strftime('%Y-%m-%d %H:%M:%S') if break_start_time else None,
        "total_break_duration": total_break_duration.total_seconds()
    }
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f)

# Function to load the saved state from a file
def load_state():
    global start_time, break_start_time, total_break_duration
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
            if state["start_time"]:
                start_time = datetime.strptime(state["start_time"], '%Y-%m-%d %H:%M:%S')
            if state["break_start_time"]:
                break_start_time = datetime.strptime(state["break_start_time"], '%Y-%m-%d %H:%M:%S')
            total_break_duration = timedelta(seconds=state["total_break_duration"])

# Function to reset the session and delete the saved state file (after work ends)
def clear_state():
    global start_time, break_start_time, total_break_duration
    start_time = None
    break_start_time = None
    total_break_duration = timedelta()
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)

def format_since(moment, now):
    """Format as HH:MM, including the date if it is not today."""
    return moment.strftime('%H:%M' if moment.date() == now.date() else '%Y-%m-%d %H:%M')


def ask_time(prompt, day, earliest=None, latest=None):
    """Ask for a time on the given day until it is valid. Returns None if left empty."""
    while True:
        answer = input(prompt).strip()
        if not answer:
            return None

        try:
            moment = datetime.combine(day, datetime.strptime(answer, '%H:%M').time())
        except ValueError:
            print("Invalid time. Please use HH:MM.")
            continue

        # The input has no seconds, so compare the earliest time by minute
        if earliest and moment < earliest.replace(second=0, microsecond=0):
            print(f"The time must not be before {earliest.strftime('%H:%M')}.")
        elif latest and moment > latest:
            print(f"The time must not be after {latest.strftime('%H:%M')}.")
        else:
            return max(moment, earliest) if earliest else moment


def print_status():
    """Print the running work session and break, if any."""
    now = datetime.now()
    print(f"\n--- Status ({now.strftime('%H:%M')}) ---")

    open_break = now - break_start_time if break_start_time else timedelta()

    if start_time is None:
        print("Not working")
    else:
        breaks = total_break_duration + open_break
        worked_hours = max(0, (now - start_time - breaks).total_seconds() / 3600)
        print(f"Working since {format_since(start_time, now)} | worked: {worked_hours:.2f}h | "
              f"breaks: {breaks.total_seconds() / 60:.0f} min")
        if start_time.date() != now.date():
            print("WARNING: this session started on an earlier day, forgot to stop work?")

    if break_start_time is not None:
        open_break_minutes = open_break.total_seconds() / 60
        hint = "  <-- still running, forgot to end it?" if open_break_minutes > LONG_BREAK_MINUTES else ""
        print(f"ON BREAK since {format_since(break_start_time, now)} ({open_break_minutes:.0f} min){hint}")


def close_open_break(work_end):
    """Ask when a still running break ended and add it to the total break time.

    Returns False if the break started after work_end, so work cannot end there.
    """
    global break_start_time, total_break_duration

    if break_start_time is None:
        return True

    since = format_since(break_start_time, datetime.now())
    if break_start_time > work_end:
        print(f"Your break started at {since}, after the end of work. Nothing was logged.")
        return False

    print(f"You are still on a break since {since}.")
    break_end = ask_time(
        "When did it end? (HH:MM, or Enter if it lasted until you stopped): ",
        break_start_time.date(), earliest=break_start_time, latest=work_end
    ) or work_end

    total_break_duration += break_end - break_start_time
    break_start_time = None
    return True


def ensure_work_log_file():
    """Create the CSV file with header if it does not exist or is empty."""
    if not os.path.exists(FILE_NAME) or os.path.getsize(FILE_NAME) == 0:
        with open(FILE_NAME, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(CSV_HEADER)

# Function to start working (logs the start time)
def start_work():
    global start_time
    if start_time is None:
        start_time = datetime.now()
        print(f"Started working at {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        save_state()
    else:
        print("You have already started work!")

# Function to stop working and calculate time worked
def stop_work():
    global start_time, total_break_duration
    if start_time is None:
        print("You haven't started work yet!")
        return

    end_time = datetime.now()
    if not close_open_break(end_time):
        return

    total_minutes = (end_time - start_time).total_seconds() / 60
    break_minutes = max(0, round(total_break_duration.total_seconds() / 60))
    worked_minutes = max(0, total_minutes - break_minutes)
    hours_worked = worked_minutes / 60
    print(f"Stopped working at {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total time worked (excluding breaks): {hours_worked:.2f} hours")
    
    log_work(start_time, end_time, break_minutes, entry_type="WORK")
    
    clear_state()

# Function to start a break
def start_break():
    global break_start_time
    if break_start_time is None:
        break_start_time = datetime.now()
        print(f"Started break at {break_start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        save_state()
    else:
        print("You are already on a break!")

# Function to end a break
def end_break():
    global break_start_time, total_break_duration
    if break_start_time is not None:
        break_end_time = datetime.now()
        break_duration = break_end_time - break_start_time
        total_break_duration += break_duration
        print(f"Ended break at {break_end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total break time: {break_duration.total_seconds() / 60:.2f} minutes")
        break_start_time = None
        save_state()
    else:
        print("You haven't started a break yet!")

# Function to log the working hours to a CSV file
def log_work(start_time, end_time, break_minutes, entry_type="WORK", day_amount=""):
    ensure_work_log_file()

    start_value = ""
    end_value = ""

    if entry_type == "WORK":
        start_value = start_time.strftime('%H:%M:%S')
        end_value = end_time.strftime('%H:%M:%S')

    date_value = start_time.strftime('%Y-%m-%d')
    with open(FILE_NAME, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([
            date_value,
            start_value,
            end_value,
            str(int(round(break_minutes))),
            entry_type,
            str(day_amount) if day_amount != "" else ""
        ])

    print(f"Work logged for {date_value}")

# Function to manually start work
def manual_start_work():
    global start_time

    clear_console()
    print_status()

    today = datetime.now().date()
    new_start_time = ask_time("Enter the start time (HH:MM, or Enter to cancel): ", today)
    if new_start_time is None:
        print("Cancelled.")
        return

    start_time = new_start_time
    save_state()
    print(f"Manual work started on {today} at {start_time.time()}.")

# Function to manually end work
def manual_end_work():
    global start_time, total_break_duration

    clear_console()
    print_status()

    if start_time is None:
        print("No work start entry found!")
        return

    # Use the day the session started, in case stopping was forgotten on an earlier day
    end_time = ask_time("Enter the end time (HH:MM, or Enter to cancel): ", start_time.date(), earliest=start_time)
    if end_time is None:
        print("Cancelled.")
        return
    if not close_open_break(end_time):
        return

    total_minutes = (end_time - start_time).total_seconds() / 60
    break_minutes = max(0, round(total_break_duration.total_seconds() / 60))
    worked_minutes = max(0, total_minutes - break_minutes)
    hours_worked = worked_minutes / 60

    log_work(start_time, end_time, break_minutes, entry_type="WORK")
    clear_state()

    print(f"Manual work ended at {end_time.time()}. Total hours worked: {hours_worked:.2f}.")

# Function to manually start break
def manual_start_break():
    global break_start_time

    clear_console()
    print_status()

    day = start_time.date() if start_time else datetime.now().date()
    new_break_start_time = ask_time(
        "Enter the start time for break (HH:MM, or Enter to cancel): ", day, earliest=start_time
    )
    if new_break_start_time is None:
        print("Cancelled.")
        return

    break_start_time = new_break_start_time
    save_state()
    print(f"Manual break started on {day} at {break_start_time.time()}.")

# Function to manually end break
def manual_end_break():
    global break_start_time, total_break_duration

    clear_console()
    print_status()

    if break_start_time is None:
        print("No break start entry found!")
        return

    day = break_start_time.date()
    end_time = ask_time(
        "Enter the end time for break (HH:MM, or Enter to cancel): ", day, earliest=break_start_time
    )
    if end_time is None:
        print("Cancelled.")
        return

    break_duration = end_time - break_start_time
    total_break_duration += break_duration
    break_start_time = None
    save_state()
    print(f"Manual break ended on {day} at {end_time.time()}. "
          f"Break duration: {break_duration.total_seconds() / 60:.0f} minutes.")

# Function to manually log work for a past day
def manual_log():
    clear_console()
    try:
        date_str = input("Enter the date for the work log (YYYY-MM-DD): ")
        work_date = datetime.strptime(date_str, '%Y-%m-%d')

        start_time = ask_time("Enter start time (HH:MM, or Enter to cancel): ", work_date.date())
        if start_time is None:
            print("Cancelled.")
            return

        end_time = ask_time("Enter end time (HH:MM, or Enter to cancel): ", work_date.date(), earliest=start_time)
        if end_time is None:
            print("Cancelled.")
            return

        break_time_minutes_input = input("Enter total break time in minutes (optional, press Enter to skip): ")
        break_minutes = max(0, int(break_time_minutes_input)) if break_time_minutes_input else 0

        total_minutes = (end_time - start_time).total_seconds() / 60
        worked_minutes = max(0, total_minutes - break_minutes)
        hours_worked = worked_minutes / 60

        log_work(start_time, end_time, break_minutes, entry_type="WORK")
        print(f"Manually logged {hours_worked:.2f} hours for {work_date.strftime('%Y-%m-%d')}")

    except ValueError as e:
        print(f"Error: {e}. Please enter the date and times in the correct format.")

def get_paid_time_off_for_year(year):
    """Return the paid time off days of a year as (used, planned after today)."""
    used_days = 0.0
    planned_days = 0.0
    today = datetime.now().date()

    if not os.path.exists(FILE_NAME):
        return used_days, planned_days

    with open(FILE_NAME, mode='r') as file:
        reader = csv.reader(file)
        for row in reader:
            parsed = parse_log_row(row)
            if not parsed:
                continue

            if parsed["entry_type"] != "PAID_TIME_OFF":
                continue

            if parsed["date"].year != year:
                continue

            day_amount = parsed["day_amount"] if parsed["day_amount"] is not None else 1.0
            if parsed["date"] > today:
                planned_days += day_amount
            else:
                used_days += day_amount

    return used_days, planned_days


def get_day_amount_input():
    while True:
        print("1. Full day")
        print("2. Half day")
        day_choice = input("Choose duration: ").strip()
        if day_choice == '1':
            return 1.0
        if day_choice == '2':
            return 0.5
        print("Invalid duration choice. Please enter 1 or 2.")


def day_amount_label(day_amount):
    return "full day" if abs(day_amount - 1.0) < 0.001 else "half day"

# Function to manually log paid time off (full or half day)
def manual_log_paid_time_off():
    clear_console()

    day_amount = get_day_amount_input()

    date_str = input("Enter the date for paid time off (YYYY-MM-DD): ")

    try:
        pto_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        current_year = datetime.now().year

        if pto_date.year == current_year:
            booked_holidays = sum(get_paid_time_off_for_year(current_year))
            if booked_holidays + day_amount > TOTAL_HOLIDAYS:
                print("You do not have enough paid time off remaining for this entry.")
                return

        log_work(pto_date, pto_date, 0, entry_type="PAID_TIME_OFF", day_amount=day_amount)

        remaining_holidays = TOTAL_HOLIDAYS - sum(get_paid_time_off_for_year(current_year))
        print(
            f"Paid time off ({day_amount_label(day_amount)}) logged for {pto_date.strftime('%Y-%m-%d')}. "
            f"You have {remaining_holidays:.1f} days remaining in {current_year}."
        )
        if pto_date.year != current_year:
            print("This entry is outside the current year and does not affect the current-year balance.")

    except ValueError:
        print("Invalid date format. Please use YYYY-MM-DD.")

# Function to manually log a public holiday
def manual_log_public_holiday():
    clear_console()

    day_amount = get_day_amount_input()

    date_str = input("Enter the date for the public holiday (YYYY-MM-DD): ")

    try:
        public_holiday_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        log_work(
            public_holiday_date,
            public_holiday_date,
            0,
            entry_type="PUBLIC_HOLIDAY",
            day_amount=day_amount
        )

        print(
            f"Public holiday ({day_amount_label(day_amount)}) logged for "
            f"{public_holiday_date.strftime('%Y-%m-%d')}. Paid time off balance unchanged."
        )

    except ValueError:
        print("Invalid date format. Please use YYYY-MM-DD.")

# Function to manually log a compensation day (full or half day)
def manual_log_compensation_day():
    clear_console()

    day_amount = get_day_amount_input()

    date_str = input("Enter the date for the compensation day (YYYY-MM-DD): ")

    try:
        compensation_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        log_work(compensation_date, compensation_date, 0, entry_type="COMPENSATION", day_amount=day_amount)

        print(f"Compensation ({day_amount_label(day_amount)}) logged for {compensation_date.strftime('%Y-%m-%d')}.")

    except ValueError:
        print("Invalid date format. Please use YYYY-MM-DD.")


def manual_log_sick_day():
    clear_console()

    date_str = input("Enter the date for the sick day (YYYY-MM-DD): ")

    try:
        sick_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        log_work(sick_date, sick_date, 0, entry_type="SICK_DAY", day_amount=1.0)
        print(f"Sick day logged for {sick_date.strftime('%Y-%m-%d')}.")
    except ValueError:
        print("Invalid date format. Please use YYYY-MM-DD.")


def manual_log_leave_submenu():
    clear_console()
    print("\n--- Leave Logging ---")
    print("1. Compensation (full/half day)")
    print("2. Paid Time Off (full/half day)")
    print("3. Sick Day (full day)")
    print("4. Public Holiday (full/half day)")

    leave_choice = input("Choose leave type: ").strip()

    if leave_choice == '1':
        manual_log_compensation_day()
    elif leave_choice == '2':
        manual_log_paid_time_off()
    elif leave_choice == '3':
        manual_log_sick_day()
    elif leave_choice == '4':
        manual_log_public_holiday()
    else:
        print("Invalid leave option, please try again.")


def parse_log_row(row):
    if len(row) < 6:
        return None

    if row[:6] == CSV_HEADER:
        return None

    try:
        date = datetime.strptime(row[0], '%Y-%m-%d').date()
    except ValueError:
        return None

    try:
        break_minutes = int(float(row[3]))
    except ValueError:
        return None

    entry_type = (row[4] or "WORK").strip().upper()
    try:
        day_amount = float(row[5]) if row[5] != "" else None
    except ValueError:
        day_amount = None

    return {
        "date": date,
        "start": row[1],
        "end": row[2],
        "break_minutes": break_minutes,
        "entry_type": entry_type,
        "day_amount": day_amount
    }


def get_entry_hour_split(parsed):
    entry_type = parsed["entry_type"]

    if entry_type == "WORK":
        try:
            start_time = datetime.strptime(parsed["start"], '%H:%M:%S')
            end_time = datetime.strptime(parsed["end"], '%H:%M:%S')
        except ValueError:
            return 0.0, 0.0

        total_minutes = (end_time - start_time).total_seconds() / 60
        worked_minutes = max(0, total_minutes - parsed["break_minutes"])
        return worked_minutes / 60, 0.0

    if entry_type in {"PAID_TIME_OFF", "PUBLIC_HOLIDAY"}:
        day_amount = parsed["day_amount"] if parsed["day_amount"] is not None else 1.0
        return 0.0, DAILY_WORK_HOURS * day_amount

    if entry_type == "SICK_DAY":
        # Sick day credit is resolved at day aggregation level to avoid
        # stacking fixed sick-day credit on top of actually worked hours.
        return 0.0, 0.0

    if entry_type == "COMPENSATION":
        return 0.0, 0.0

    return 0.0, 0.0


def build_leave_label(entry_type, day_amount):
    if entry_type == "PAID_TIME_OFF":
        if day_amount is None:
            return "paid time off"
        return f"paid time off ({day_amount_label(day_amount)})"
    if entry_type == "COMPENSATION":
        if day_amount is None:
            return "compensation"
        return f"compensation ({day_amount_label(day_amount)})"
    if entry_type == "SICK_DAY":
        return "sick day"
    if entry_type == "PUBLIC_HOLIDAY":
        if day_amount is None:
            return "public holiday"
        return f"public holiday ({day_amount_label(day_amount)})"
    return ""

# Function to view the work logs with weekly aggregation and pensum comparison
def view_work_log():
    clear_console()
    try:
        daily_worked_hours = defaultdict(float)
        daily_credited_hours = defaultdict(float)
        daily_pensum_hours = defaultdict(float)
        daily_breaks = defaultdict(float)
        daily_labels = defaultdict(set)
        daily_has_sick_day = defaultdict(bool)
        weekly_worked_hours = defaultdict(float)
        weekly_pensum_hours = defaultdict(float)
        planned_entries = []
        today = datetime.now().date()

        with open(FILE_NAME, mode='r') as file:
            reader = csv.reader(file)
            for row in reader:
                parsed = parse_log_row(row)
                if not parsed:
                    continue

                date = parsed["date"]
                entry_type = parsed["entry_type"]

                # Future entries only count once their day arrives
                if date > today:
                    label = build_leave_label(entry_type, parsed["day_amount"]) or entry_type.lower()
                    planned_entries.append((date, label))
                    continue

                worked_hours, credited_hours = get_entry_hour_split(parsed)

                daily_worked_hours[date] += worked_hours
                daily_credited_hours[date] += credited_hours
                if entry_type == "SICK_DAY":
                    daily_has_sick_day[date] = True

                if entry_type == "WORK":
                    daily_breaks[date] += parsed["break_minutes"]
                else:
                    label = build_leave_label(entry_type, parsed["day_amount"])
                    if label:
                        daily_labels[date].add(label)

        # Finalize daily pensum-relevant hours. For sick days, count either the
        # daily pensum or worked hours (whichever is higher), not both.
        for date in set(daily_worked_hours.keys()) | set(daily_credited_hours.keys()) | set(daily_has_sick_day.keys()):
            worked_for_day = daily_worked_hours[date]
            credited_for_day = daily_credited_hours[date]

            if daily_has_sick_day[date]:
                daily_pensum_hours[date] = max(worked_for_day, DAILY_WORK_HOURS) + credited_for_day
            else:
                daily_pensum_hours[date] = worked_for_day + credited_for_day

            week_start = date - timedelta(days=date.weekday())
            weekly_worked_hours[week_start] += worked_for_day
            weekly_pensum_hours[week_start] += daily_pensum_hours[date]

        # Print daily hours block-wise by week
        current_week = None
        total_worked_all_weeks = 0
        total_pensum_relevant_all_weeks = 0
        total_diff_all_weeks = 0 
        print("\nWeekly Work Log")
        print("-" * 50)

        for date in sorted(daily_pensum_hours.keys()):
            week_start = date - timedelta(days=date.weekday())  # Monday of the current week
            if current_week != week_start:
                if current_week is not None:
                    # Calculate the pensum for the week
                    if current_week == today - timedelta(days=today.weekday()):  # If it's the current week
                        # Determine how many weekdays (Mon-Fri) have passed, excluding today if not complete
                        days_worked = today.weekday()  # Monday = 0, Friday = 4
                        
                        # Check if today's work hours have been fully logged
                        if today in daily_pensum_hours:
                            today_hours = daily_pensum_hours[today]
                            if today_hours > 0:
                                days_worked = today.weekday() + 1
                                
                        current_pensum = PENSUM * (days_worked / WORKDAYS)  # Adjust pensum for workdays
                    else:
                        current_pensum = PENSUM
                    
                    week_diff = weekly_pensum_hours[current_week] - current_pensum
                    total_diff_all_weeks += week_diff
                    sign = "+" if week_diff > 0 else ""
                    print(f"Total for week starting {current_week.strftime('%Y-%m-%d')}: "
                        f"worked: {weekly_worked_hours[current_week]:.2f}h, "
                        f"pensum: {weekly_pensum_hours[current_week]:.2f}h, "
                        f"diff: {sign}{week_diff:.2f}h")
                    print("-" * 50)
                current_week = week_start

            worked_for_day = daily_worked_hours[date]
            pensum_for_day = daily_pensum_hours[date]
            total_break_for_day = daily_breaks[date]
            labels = sorted(daily_labels[date])

            detail_parts = []
            if total_break_for_day > 0:
                detail_parts.append(f"Break: {total_break_for_day:.0f} minutes")
            if labels:
                detail_parts.append(", ".join(labels))

            line = f"{date.strftime('%a, %Y-%m-%d')}: worked: {worked_for_day:.2f}h"
            if abs(pensum_for_day - worked_for_day) > 0.005:
                line += f", counted: {pensum_for_day:.2f}h"

            if detail_parts:
                print(f"{line} ({'; '.join(detail_parts)})")
            else:
                print(line)

            total_worked_all_weeks += worked_for_day
            total_pensum_relevant_all_weeks += pensum_for_day

        if current_week is not None:
            if current_week == today - timedelta(days=today.weekday()):
                days_worked = today.weekday()  # Monday = 0, Friday = 4

                if today in daily_pensum_hours:  # If today's hours are logged
                    today_hours = daily_pensum_hours[today]
                    if today_hours > 0:
                        days_worked = today.weekday() + 1

                current_pensum = PENSUM * (days_worked / WORKDAYS)
            else:
                current_pensum = PENSUM

            week_diff = weekly_pensum_hours[current_week] - current_pensum
            total_diff_all_weeks += week_diff
            sign = "+" if week_diff > 0 else ""
            print(f"Total for week starting {current_week.strftime('%Y-%m-%d')}: "
                f"worked: {weekly_worked_hours[current_week]:.2f}h, "
                f"pensum: {weekly_pensum_hours[current_week]:.2f}h, "
                f"diff: {sign}{week_diff:.2f}h")

        # Summary
        print("-" * 50)
        overall_sign = "+" if total_diff_all_weeks > 0 else ""
        print(f"Total actually worked: {total_worked_all_weeks:.2f}h")
        print(f"Total counted: {total_pensum_relevant_all_weeks:.2f}h")
        print(f"Overall difference from pensum: {overall_sign}{total_diff_all_weeks:.2f}h")

        current_year = datetime.now().year
        used_holidays, planned_holidays = get_paid_time_off_for_year(current_year)
        remaining_holidays = TOTAL_HOLIDAYS - used_holidays - planned_holidays
        print(f"Paid time off ({current_year}):")
        print(f"   Used: {used_holidays:.1f}, planned: {planned_holidays:.1f}, "
              f"remaining: {remaining_holidays:.1f} of {TOTAL_HOLIDAYS} days")

        if planned_entries:
            print("\nPlanned (not counted yet):")
            for date, label in sorted(planned_entries):
                print(f"   {date.strftime('%a, %Y-%m-%d')}: {label}")

    except FileNotFoundError:
        print("No work log found. Start logging your hours first.")

    input("\nPress Enter to return to the main menu...")
    clear_console()

# Main menu to navigate the program
def main_menu():
    clear_console()
    ensure_work_log_file()
    load_state()

    while True:
        print_status()
        print("\n--- Live Commands ---")
        print("1.  Start Work")
        print("2.  Stop Work")
        print("3.  Start Break")
        print("4.  End Break")

        print("\n--- Manual Commands ---")
        print("5.  Manually Start Work")
        print("6.  Manually Stop Work")
        print("7.  Manually Start Break")
        print("8.  Manually End Break")
        print("9.  Manual Log for a Past Day")
        print("10. Log Leave (Compensation / Paid Time Off / Sick Day / Public Holiday)")

        print("\n--- View and Exit ---")
        print("11. View Work Log")
        print("12. Exit")

        choice = input("Enter your choice (Enter to refresh the status): ").strip()

        if choice == '':
            clear_console()
        elif choice == '1':
            start_work()
        elif choice == '2':
            stop_work()
        elif choice == '3':
            start_break()
        elif choice == '4':
            end_break()
        elif choice == '5':
            manual_start_work()
        elif choice == '6':
            manual_end_work()
        elif choice == '7':
            manual_start_break()
        elif choice == '8':
            manual_end_break()
        elif choice == '9':
            manual_log()
        elif choice == '10':
            manual_log_leave_submenu()
        elif choice == '11':
            view_work_log()
        elif choice == '12':
            print("Exiting the program.")
            break
        else:
            print("Invalid option, please try again.")

# Main call
if __name__ == "__main__":
    main_menu()