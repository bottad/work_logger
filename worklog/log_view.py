"""Prints the weekly work log."""

import config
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


def print_work_log(work_log, holidays):
    print("\nWeekly Work Log")
    print(SEPARATOR)
    for week in work_log.weeks:
        print_week(week)
    print_summary(work_log)
    print_holidays(holidays)
    if work_log.planned:
        print_planned(work_log.planned)


def print_week(week):
    for day in week.days:
        print_day(day)

    hint = "" if week.days else "  <-- no entries"
    print(f"Total for week starting {week.start.strftime('%Y-%m-%d')}: "
          f"worked: {week.worked:.2f}h, "
          f"counted: {week.counted:.2f}h, "
          f"expected: {week.expected:.2f}h, "
          f"diff: {format_difference(week.difference)}{hint}")
    print(SEPARATOR)


def print_day(day):
    line = f"{day.date.strftime('%a, %Y-%m-%d')}: worked: {day.worked:.2f}h"
    if abs(day.counted - day.worked) > 0.005:
        line += f", counted: {day.counted:.2f}h"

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
        print(f"WARNING: there are entries before START_DATE ({config.START_DATE}), they count fully as overtime.")
    print(f"Total actually worked: {work_log.worked:.2f}h")
    print(f"Total counted: {work_log.counted:.2f}h")
    print(f"Overall difference from pensum: {format_difference(work_log.difference)}")


def print_holidays(holidays):
    print(f"Paid time off ({holidays.year}):")
    print(f"   Used: {holidays.used:.1f}, planned: {holidays.planned:.1f}, "
          f"remaining: {holidays.remaining:.1f} of {config.TOTAL_HOLIDAYS} days")


def print_planned(entries):
    print("\nPlanned (not counted yet):")
    labels = [
        (entry.date, format_leave(entry) if entry.entry_type in LEAVE_NAMES else entry.entry_type.lower())
        for entry in entries
    ]
    for date, label in sorted(labels):
        print(f"   {date.strftime('%a, %Y-%m-%d')}: {label}")
