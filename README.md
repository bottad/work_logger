# Work Logger

This Python program is designed to track working hours, breaks, and holidays. It provides both real-time tracking and manual entry options, making it flexible for various workflows.

## Features

- **Start/Stop Work Sessions**: Automatically track your work hours and breaks.
- **Manual Logging**: Manually log work hours or breaks for current or past days.
- **Leave Tracking**: Log paid time off, compensation days, and sick days from one menu entry.
- **Public Holidays**: Log public holidays which count as full working hours but don't affect your holiday balance.
- **View Work Log**: View work hours with weekly aggregation and compare with your weekly pensum (default 37.8 hours, 90% of 42).
- **Status Display**: The menu shows the running session, worked time, breaks, and a warning if a break or session seems forgotten. Press Enter in the main menu to refresh it.
- **Forgotten Breaks**: Stopping work during a break asks when the break ended.
- **Save and Load State**: Work sessions are saved in case of program exit, so you can resume where you left off.

## Prerequisites

- Python 3.x

### Installation

1. Clone this repository:
    ```bash
    git clone <your-repository-url>
    cd <repository-folder>
    ```

2. Make sure the `data` folder exists:
    ```
    data/
    ├── work_hours.csv (work log created by the program)
    └── work_state.json (temporary file created by the program)
    ```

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

11. **View Work Log**: Display your work hours, grouped weekly. Each week shows the hours worked, counted (including leave), expected, and the difference.
12. **Exit**: Exit the program.

### File Structure

The program uses the following files to store data:

- `data/work_hours.csv`: Stores typed work and leave entries using this schema:
   - `date,start,end,break_minutes,entry_type,day_amount`
   - `entry_type` values: `WORK`, `PAID_TIME_OFF`, `COMPENSATION`, `SICK_DAY`, `PUBLIC_HOLIDAY`
- `data/work_state.json`: Saves the current work session's state until this work day is finished (start time, break time).

Paid time off usage is derived directly from `data/work_hours.csv` by summing `PAID_TIME_OFF` entries in the current calendar year.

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

Only paid time off entries from the current year reduce the shown holiday balance.

Leave can be logged ahead. Entries after today are listed as planned and only count towards your hours once their day arrives. Planned paid time off is already deducted from the remaining days.

### Customization

Change these settings in `config.py`:

- `PENSUM` is your weekly pensum in hours (default `42 * 0.9` = 37.8). A full day of leave counts as one fifth of it (7.56 hours).
- `TOTAL_HOLIDAYS` is your number of paid holidays per year (default 21).
- `START_DATE` is the first day of your contract. Hours are expected from that day on, and weeks without entries count as missing hours.
- `LONG_BREAK_MINUTES` sets after how many minutes a running break is flagged as possibly forgotten (default 90).

### Code Structure

- `work_logger.py`: start file with the main menu
- `config.py`: your settings
- `worklog/`:
   - `work_session.py`: the running session, with its start, breaks and time worked
   - `file_handler.py`: reads and writes the files in `data/`
   - `balance_calc.py`: calculates daily, weekly and expected hours, and the holiday balance
   - `log_view.py`: prints the weekly work log
   - `status_view.py`: prints the status above the menus
   - `work_menu.py`: menu options for work and breaks
   - `leave_menu.py`: menu option for leave
   - `user_input.py`: asks for times, dates and full or half days
- `tests/`: run them with `python -m unittest`

### Data Backup

Make sure to back up the `data/work_hours.csv` file regularly to avoid losing your work log history.

### License

This project is licensed under the [MIT License](LICENSE.md). You are free to use, modify, and distribute this software, provided that the original license and copyright notice are included in all copies or substantial portions of the software.