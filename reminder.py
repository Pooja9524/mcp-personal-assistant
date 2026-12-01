from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from winotify import Notification

from db import get_conn


def show_popup(title: str, message: str):
    """Show a Windows desktop notification. Never crashes the checker if it fails."""
    try:
        Notification(
            app_id="Personal Assistant",  # name shown on the pop-up
            title=title,                  # bold first line
            msg=message,                  # body text
            duration="long",              # stays on screen longer than "short"
        ).show()
    except Exception as error:
        # If the pop-up fails, the terminal reminder below still works
        print(f"(Could not show pop-up: {error})")


def check_due_tasks():
    """Find tasks that are due, remind about each one, and mark them as reminded."""
    with get_conn() as conn:
        # One statement does both jobs: it flags the due tasks as reminded AND
        # returns them, so a task can never be reminded twice.
        rows = conn.execute(
            """
            UPDATE tasks SET reminded = TRUE
            WHERE done = FALSE            -- still pending
              AND reminded = FALSE        -- not reminded yet
              AND due_at IS NOT NULL      -- has a due time
              AND due_at <= now()         -- the time has come
            RETURNING id, title, due_at
            """
        ).fetchall()

    for task_id, title, due_at in rows:
        due_text = due_at.astimezone().strftime("%d-%m-%Y %H:%M")
        # 1. Print in the terminal (as before)
        print(f"\n*** REMINDER: {title} (task #{task_id}, due {due_text}) ***")
        # 2. Show the desktop pop-up (new)
        show_popup("Task due", f"{title}\nDue: {due_text}")


scheduler = BlockingScheduler()

# Check every 30 seconds. next_run_time=datetime.now() also makes it check
# once immediately at startup instead of waiting the first 30 seconds.
scheduler.add_job(check_due_tasks, "interval", seconds=30, next_run_time=datetime.now())

print("Reminder checker started (checks every 30 seconds). Press Ctrl+C to stop.")
try:
    scheduler.start()  # blocks here, running the job on schedule
except KeyboardInterrupt:
    print("Reminder checker stopped.")