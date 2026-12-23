# Work Logger

This Python program is designed to track working hours, breaks, and holidays. It provides both real-time tracking and manual entry options, making it flexible for various workflows.

## Features

- **Start/Stop Work Sessions**: Automatically track your work hours and breaks.
- **Manual Logging**: Manually log work hours or breaks for current or past days.
- **Leave Tracking**: Log paid time off, compensation days, and sick days from one menu entry.
- **Public Holidays**: Log public holidays which count as full working hours but don't affect your holiday balance.
- **View Work Log**: View work hours with weekly aggregation and compare with your expected hours.
- **Yearly Logs**: Each year has its own log and settings. Overtime and unused holidays are carried over.
- **Status Display**: The menu shows the running session, worked time, breaks, and a warning if a break or session seems forgotten. Press Enter in the main menu to refresh it.
- **Forgotten Breaks**: Stopping work during a break asks when the break ended.
- **Save and Load State**: Work sessions are saved in case of program exit, so you can resume where you left off.

## Prerequisites

- Python 3.11 or newer

### Installation

1. Clone this repository:
    ```bash
    git clone <your-repository-url>
    cd <repository-folder>
    ```

2. Start the program. It asks for your settings and creates the files it needs.

### Usage

Run the program with:
```bash
python work_logger.py
```

### Main Menu

Once the program is running, you can use the following options from the main menu:

#### Live Commands

1. **Start Work**: Begin a new work session.
2. **Stop Work**: End the current work session and calculate total hours worked (excluding breaks).
3. **Start Break**: Begin a break.
4. **End Break**: End the break and track the break duration.

#### Manual Commands

5. **Manually Start Work**: Log the start time manually.
6. **Manually Stop Work**: Log the end time manually.
7. **Manually Start Break**: Log a break start time manually.
8. **Manually End Break**: Log a break end time manually.
9. **Manual Log for a Past Day**: Enter work logs for a previous date.
10. **Log Leave**: Open submenu for compensation day (full/half), paid time off (full/half), sick day (full), or public holiday (full/half).

#### View and Exit

11. **View Work Log**: Display your work hours, grouped weekly. Each week shows the hours worked and the difference from the expected hours. The counted hours, which include leave, are only shown if they differ from the hours worked. The expected hours are only shown for special weeks: at the start of your contract, at New Year, and when the pensum changes.
12. **View Past Year**: Display the work log of an earlier year.
13. **Exit**: Exit the program.

### File Structure

The program uses the following files to store data:

- `data/<year>/settings.toml`: The settings of the year.
- `data/<year>/work_hours.csv`: Stores the work and leave entries of the year using this schema:
   - `date,start,end,break_minutes,entry_type,day_amount`
   - `entry_type` values: `WORK`, `PAID_TIME_OFF`, `COMPENSATION`, `SICK_DAY`, `PUBLIC_HOLIDAY`
   - The entries are sorted by date whenever one is added.
- `data/work_state.json`: Saves the current work session's state until this work day is finished (start time, break time).

### Example Workflow

#### Real Time:

1. Start your workday by selecting **Start Work**.
2. Take a break using **Start Break** and **End Break**.
3. End your workday by selecting **Stop Work**. Your hours will be logged automatically.
4. View your work logs and compare against the weekly pensum using **View Work Log**.

#### Manual:

**You forgot to log something today:** use options 5 to 8 to enter the time yourself. For example, you started at 09:00 and had lunch from 12:30 to 13:15, but only open the program in the afternoon:

1. **Manually Start Work**:
   ```
   Enter the start time (HH:MM, or Enter to cancel): 09:00
   ```

2. **Manually Start Break**:
   ```
   Enter the start time for break (HH:MM, or Enter to cancel): 12:30
   ```

3. **Manually End Break**:
   ```
   Enter the end time for break (HH:MM, or Enter to cancel): 13:15
   ```

4. At the end of the day, select **Stop Work** as usual, or **Manually Stop Work** to enter an earlier time:
   ```
   Enter the end time (HH:MM, or Enter to cancel): 17:30
   ```

**You forgot to log a whole past day:** use **Manual Log for a Past Day**, for example after working on-site without your computer:

```
Enter the date for the work log (YYYY-MM-DD): 2026-03-02
Enter start time (HH:MM, or Enter to cancel): 09:00
Enter end time (HH:MM, or Enter to cancel): 17:30
Enter total break time in minutes (optional, press Enter to skip): 45
```

**You forgot to stop work on an earlier day:** use **Manually Stop Work**. The end time is logged for the day the session started.

### Leave Types

**Paid Time Off**: A personal day off from your allotted holiday balance. Full day logs one daily pensum, half day logs half pensum.

**Compensation Day**: Logged as 0 working hours (full or half day marker).

**Sick Day**: Logged as one full daily pensum.

**Public Holiday**: A national or company-wide holiday. Logging a public holiday works like paid time off (full or half day) and does not reduce paid time off balance.

Leave can be logged ahead. Entries after today are listed as planned and only count towards your hours once their day arrives. Planned paid time off is already deducted from the remaining days. Leave for the next year is not checked against your holidays.

### Customization

The settings of each year are in `data/<year>/settings.toml`:

- `start_date`: hours are expected from this day on, for example the first day of your contract. Weeks without entries count as missing hours.
- `weekly_hours`: weekly hours at 100%.
- `workdays`: workdays per week, starting on Monday.
- `holidays`: paid holidays, without days carried over.
- `[pensum]`: the pensum from 0 to 1, valid from each date on. Add a line for a change during the year:
   ```toml
   [pensum]
   2026-03-01 = 0.9
   2026-10-01 = 0.8
   ```
- `[carryover]`: optional, changes what is taken over from the last year. See [Carryover](#carryover).

A full day of leave counts as one workday at the pensum valid on that day.

### New Year

When you first use the program in a new year, it asks for the weekly hours, pensum and holidays. Press Enter to keep the values of the last year.

The week at New Year is split: each year only expects and shows its own days.

### Carryover

A new year starts with the balance and the unused holidays of the last year. Nothing has to be entered: the program calculates the last year from its log each time. If you correct an entry of the last year later, the new year changes with it.

- **Hours**: overtime is added to the new balance, and missing hours are taken off.
- **Holidays**: unused days are added to the `holidays` of the new year.

For example, 2026 ends with +25 hours and 1.5 unused days, and 2027 has 25 holidays. 2027 then starts with +25 hours and 26.5 days.

To change this, add options under `[carryover]` in the settings of the **new** year, here `data/2027/settings.toml`:

| Option | What it does | Result for the example |
|---|---|---|
| none | Carries over everything | +25 hours, 1.5 days |
| `paid_out_hours = 10` | Takes off overtime that was paid out | +15 hours |
| `max_hours = 20` | Carries over at most this much overtime, the rest expires | +20 hours |
| `max_holidays = 1` | Carries over at most this many unused holidays, the rest expires | 1 day |
| `hours = 5` | Carries over exactly this, whatever the last year says | +5 hours |
| `holidays = 0` | Carries over exactly this, whatever the last year says | 0 days |

- Paid out hours are taken off before the limit applies. With `paid_out_hours = 10` and `max_hours = 20`, the example carries over +15 hours.
- `max_hours` only limits overtime. Missing hours are always carried over in full.
- `hours` cannot be combined with `paid_out_hours` or `max_hours`, and `holidays` not with `max_holidays`.
- With `hours` or `holidays`, later corrections to the last year no longer change that value.
- The options only apply to their own year. Enter a yearly limit again in the settings of each new year.

The log view shows the hours and holidays carried over below the weeks.

### Code Structure

- `work_logger.py`: start file with the main menu
- `worklog/`:
   - `work_session.py`: the running session, with its start, breaks and time worked
   - `year_settings.py`: the settings of a year
   - `year_calc.py`: loads and calculates a year, including the carryover
   - `file_handling.py`: reads and writes the files in `data/`
   - `balance_calc.py`: calculates daily, weekly and expected hours, and the holiday balance
   - `log_view.py`: prints the weekly work log
   - `status_view.py`: prints the status above the menus
   - `work_menu.py`: menu options for work and breaks
   - `leave_menu.py`: menu option for leave
   - `year_menu.py`: menu options for the work logs, and the setup of a new year
   - `user_input.py`: asks for times, dates, numbers and full or half days
- `tests/`: run them with `python -m unittest`

### Data Backup

Make sure to back up the `data` folder regularly to avoid losing your work logs and settings.

### License

This project is licensed under the [MIT License](LICENSE.md). You are free to use, modify, and distribute this software, provided that the original license and copyright notice are included in all copies or substantial portions of the software.