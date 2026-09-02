"""
Report Agent — runs Sunday evening.

Synthesizes the week into a clear report for staff and board:
- Meals distributed
- Volunteer attendance
- Inventory consumed vs received
- Shifts needing volunteers next week
- Anything that needs attention

Sends via SMS to staff. Also stores JSON for dashboard.
"""
import json, logging
from datetime import date, timedelta
from strands import Agent
from src.agents.parsing import extract_agent_json
from src.config import BEDROCK_MODEL_ID, PANTRY_STAFF_PHONES, PANTRY_NAME
from src.tools.sms_tool import send_bulk_sms
from src.tools.storage_tool import (
    get_inventory, get_recent_inventory_logs,
    get_shifts_needing_volunteers, get_pantry_profile,
)

logger = logging.getLogger("pantrypilot.report")

_last_report: dict = {}


SYSTEM_PROMPT = f"""You are PantryPilot's weekly report generator for {PANTRY_NAME}.
Every Sunday evening you create a concise operational summary for staff.

The report SMS must:
1. Open: "[PANTRY_NAME] Weekly Report — [date range]"
2. Meals served this week (sum negative inventory_log deltas × conversion factor)
3. Volunteer shifts: how many filled vs total slots
4. Inventory highlights: what's well-stocked, what's low
5. Next week: any shifts still needing volunteers
6. One action item if anything needs attention
7. Close: "Full details at your dashboard. — PantryPilot 🥫"

Keep under 400 characters total (fits 2-3 SMS).
Tone: professional but warm — like a good ops manager.
Use ONLY dates and numbers that come from the tools or the prompt — never invent a date range.
Return JSON: {{"report_text": "...", "meals_served": N, "shifts_filled": N, "shifts_total": N, "low_items": [...]}}
meals_served, shifts_filled, shifts_total MUST be plain numbers, or null when the data doesn't exist. Never put words in those fields."""


def run_weekly_report() -> dict:
    global _last_report
    agent = Agent(
        model=BEDROCK_MODEL_ID,
        tools=[send_bulk_sms, get_inventory, get_recent_inventory_logs,
               get_shifts_needing_volunteers, get_pantry_profile],
        system_prompt=SYSTEM_PROMPT,
    )
    staff_str = ",".join(PANTRY_STAFF_PHONES)
    today = date.today()
    week_start = today - timedelta(days=6)
    prompt = f"""
    Today is {today.strftime('%A, %B %d, %Y')}. This report covers {week_start.strftime('%b %d')}–{today.strftime('%b %d')}.
    Generate and send weekly report.
    1. get_recent_inventory_logs(days=7) for this week's activity
    2. get_inventory for current levels
    3. get_shifts_needing_volunteers(days_ahead=7) for next week gaps
    4. Compose report SMS (use the date range above in the header)
    5. send_bulk_sms to: {staff_str}
    6. Return JSON with report_text, meals_served, shifts_filled, shifts_total, low_items
    """
    response = agent(prompt)
    parsed = extract_agent_json(str(response), required_keys=("report_text",))
    if not parsed:
        return {"report_sent": False}
    for key in ("meals_served", "shifts_filled", "shifts_total"):
        value = parsed.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            parsed[key] = None
    _last_report = parsed
    return _last_report


def get_last_report() -> dict:
    return _last_report
