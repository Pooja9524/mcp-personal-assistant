from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler


def say_time():
    """The job: this function is what the scheduler will run repeatedly."""
    print("Scheduler tick at", datetime.now().strftime("%H:%M:%S"))


# BlockingScheduler keeps this script running and waiting for the next job.
scheduler = BlockingScheduler()

# Run say_time every 5 seconds. Later, "every 30 seconds: check for due tasks".
scheduler.add_job(say_time, "interval", seconds=5)

print("Scheduler started. Press Ctrl+C to stop.")
try:
    scheduler.start()  # blocks here, running the job on schedule
except KeyboardInterrupt:
    print("Scheduler stopped.")