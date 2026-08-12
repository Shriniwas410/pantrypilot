"""
PantryPilot Scheduler — background jobs.
- Daily 7am: inventory low-stock check
- Daily 5pm: shift reminders for tomorrow's volunteers
- Sunday 7pm: weekly report
"""
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from src.config import REPORT_DAY, REPORT_HOUR, REMINDER_HOUR
from src.tools.storage_tool import (
    init_db, get_tomorrows_shifts, get_volunteers_for_shift,
)

logger = logging.getLogger("pantrypilot.scheduler")
_scheduler: BackgroundScheduler | None = None


def _send_shift_reminders() -> None:
    """Text every volunteer scheduled for tomorrow."""
    from src.tools.sms_tool import send_sms
    from src.config import PANTRY_ADDRESS, PANTRY_NAME
    shifts = get_tomorrows_shifts()
    for shift in shifts:
        volunteers = get_volunteers_for_shift(shift.shift_id)
        for vol in volunteers:
            msg = (f"👋 Reminder: You're volunteering at {PANTRY_NAME} tomorrow "
                   f"({shift.date}) {shift.start_time}-{shift.end_time}. "
                   f"Address: {PANTRY_ADDRESS}. Reply CANCEL if you can't make it.")
            send_sms(vol.phone, msg)
            logger.info(f"Reminded {vol.name} ({vol.phone}) for shift {shift.shift_id}")


def _daily_inventory_check() -> None:
    from src.agents.inventory_agent import run_low_inventory_check
    try:
        result = run_low_inventory_check()
        logger.info(f"Daily inventory check: {result}")
    except Exception as exc:
        logger.error(f"Inventory check failed: {exc}", exc_info=True)


def _weekly_report() -> None:
    from src.agents.report_agent import run_weekly_report
    try:
        result = run_weekly_report()
        logger.info(f"Weekly report: {result}")
    except Exception as exc:
        logger.error(f"Weekly report failed: {exc}", exc_info=True)


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    init_db()
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(_daily_inventory_check, CronTrigger(hour=7, minute=0),
                       id="inventory_check", name="Daily Inventory Check")
    _scheduler.add_job(_send_shift_reminders, CronTrigger(hour=REMINDER_HOUR, minute=0),
                       id="shift_reminders", name="Shift Reminders")
    _scheduler.add_job(_weekly_report, CronTrigger(day_of_week=REPORT_DAY, hour=REPORT_HOUR),
                       id="weekly_report", name="Weekly Report")
    _scheduler.start()
    logger.info("PantryPilot scheduler started.")
    return _scheduler
