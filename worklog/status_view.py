"""Prints the running session and break."""

# After this time, a running break is flagged as possibly forgotten
LONG_BREAK_MINUTES = 90


def format_since(moment, now):
    """Format as HH:MM, including the date if it is not today."""
    return moment.strftime('%H:%M' if moment.date() == now.date() else '%Y-%m-%d %H:%M')


def print_status(session, now):
    print(f"\n--- Status ({now.strftime('%H:%M')}) ---")

    if session.start is None:
        print("Not working")
    else:
        print(f"Working since {format_since(session.start, now)} | "
              f"worked: {session.worked_hours(now):.2f}h | "
              f"breaks: {session.total_breaks(now).total_seconds() / 60:.0f} min")
        if session.start.date() != now.date():
            print("WARNING: this session started on an earlier day, forgot to stop work?")

    if session.break_start is not None:
        minutes = session.open_break(now).total_seconds() / 60
        hint = "  <-- still running, forgot to end it?" if minutes > LONG_BREAK_MINUTES else ""
        print(f"ON BREAK since {format_since(session.break_start, now)} ({minutes:.0f} min){hint}")
