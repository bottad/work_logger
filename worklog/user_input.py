"""Asks the user for times, dates and day amounts."""

import os
import platform
from datetime import datetime


def clear_console():
    os.system('cls' if platform.system() == 'Windows' else 'clear')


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


def ask_date(prompt):
    """Ask once for a date. Returns None if it is invalid."""
    try:
        return datetime.strptime(input(prompt), '%Y-%m-%d').date()
    except ValueError:
        print("Invalid date format. Please use YYYY-MM-DD.")
        return None


def ask_number(prompt, default, maximum):
    """Ask for a number from 0 to the maximum until it is valid. Returns the default if left empty."""
    while True:
        answer = input(f"{prompt} (Enter for {default}): ").strip()
        if not answer:
            return default

        try:
            number = float(answer)
        except ValueError:
            print("Invalid number. Please use a format like 0.9.")
            continue

        if 0 <= number <= maximum:
            return int(number) if number.is_integer() else number
        print(f"The number must be from 0 to {maximum}.")


def ask_day_amount():
    """Ask for a full or half day until the answer is valid."""
    while True:
        print("1. Full day")
        print("2. Half day")
        choice = input("Choose duration: ").strip()
        if choice == '1':
            return 1.0
        if choice == '2':
            return 0.5
        print("Invalid duration choice. Please enter 1 or 2.")
