"""Prints the weekly work log of a year."""

from worklog.balance_calc import COMPENSATION, PAID_TIME_OFF, PUBLIC_HOLIDAY, SICK_DAY

LEAVE_NAMES = {
    PAID_TIME_OFF: "paid time off",
    COMPENSATION: "compensation",
    SICK_DAY: "sick day",
    PUBLIC_HOLIDAY: "public holiday",
}
SEPARATOR = "-" * 50


def format_day_amount(day_amount):
    return "full day" if abs(day_amount - 1.0) < 0.001 else "half day"


def format_leave(entry):
    """Return the name of the leave, including its day amount if it can vary."""
    name = LEAVE_NAMES[entry.entry_type]
    if entry.entry_type == SICK_DAY or entry.day_amount is None:
        return name
    return f"{name} ({format_day_amount(entry.day_amount)})"


def format_difference(hours):
    return f"{'+' if hours > 0 else ''}{hours:.2f}h"


def format_hours(total):
    """Return the hours of a day or week. Counted hours are only shown if they differ from the worked hours."""
    text = f"worked: {total.worked:.2f}h"
    if abs(total.counted - total.worked) > 0.005:
        text += f", counted: {total.counted:.2f}h"
    return text


def print_work_log(work_log, next_year_entries=()):
    """Print the work log of a year. Entries of the next year are only listed as planned."""
    print(f"\nWeekly Work Log {work_log.settings.year}")
    print(SEPARATOR)
    for week in work_log.weeks:
        print_week(week)
    print_summary(work_log)
    print_leave(work_log)
    planned = [*work_log.planned, *next_year_entries]
    if planned:
        print_planned(planned)


def print_week(week):
    for day in week.days:
        print_day(day)

    expected = "" if week.is_regular else f", expected: {week.expected:.2f}h"
    hint = "" if week.days else "  <-- no entries"
    print(f"Total for week starting {week.start.strftime('%Y-%m-%d')}: "
          f"{format_hours(week)}{expected}, diff: {format_difference(week.difference)}{hint}")
    print(SEPARATOR)


def print_day(day):
    line = f"{day.date.strftime('%a, %Y-%m-%d')}: {format_hours(day)}"

    details = []
    if day.break_minutes > 0:
        details.append(f"Break: {day.break_minutes} minutes")
    leave = {format_leave(entry) for entry in day.entries if entry.entry_type in LEAVE_NAMES}
    if leave:
        details.append(", ".join(sorted(leave)))
    if details:
        line += f" ({'; '.join(details)})"
    print(line)


def print_summary(work_log):
    if work_log.starts_too_early:
        print(f"WARNING: there are entries before start_date ({work_log.settings.start_date}), "
              "they count fully as overtime.")
    print(f"Total actually worked: {work_log.worked:.2f}h")
    print(f"Total counted: {work_log.counted:.2f}h")
    if work_log.carried_over_hours:
        print(f"Difference this year: {format_difference(work_log.year_difference)}")
        print(f"Carried over from {work_log.settings.year - 1}: {format_difference(work_log.carried_over_hours)}")
    print(f"Overall difference from pensum: {format_difference(work_log.difference)}")


def print_leave(work_log):
    holidays = work_log.holidays
    year = work_log.settings.year
    carried_over = f" ({holidays.carried_over:.1f} from {year - 1})" if holidays.carried_over else ""
    print(f"Paid time off ({year}):")
    print(f"   Used: {holidays.used:.1f}, planned: {holidays.planned:.1f}, "
          f"remaining: {holidays.remaining:.1f} of {holidays.total:.1f} days{carried_over}")
    print(f"Other leave ({year}):")
    print(f"   Sick: {work_log.count_leave_days(SICK_DAY):.1f}, "
          f"public holidays: {work_log.count_leave_days(PUBLIC_HOLIDAY):.1f}, "
          f"compensation: {work_log.count_leave_days(COMPENSATION):.1f} days")


def print_planned(entries):
    print("\nPlanned (not counted yet):")
    labels = [
        (entry.date, format_leave(entry) if entry.entry_type in LEAVE_NAMES else entry.entry_type.lower())
        for entry in entries
    ]
    for date, label in sorted(labels):
        print(f"   {date.strftime('%a, %Y-%m-%d')}: {label}")
