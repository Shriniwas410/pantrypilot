"""
PantryPilot AgentCore runtime entry point.
"""
from strands import Agent
from strands.agent.agentcore import AgentCoreRuntime
from src.config import BEDROCK_MODEL_ID
from src.tools.storage_tool import (
    get_volunteer_by_phone, register_volunteer, get_open_shifts,
    book_shift, cancel_booking, get_volunteer_shifts,
    get_shifts_needing_volunteers, get_inventory, log_inventory_change,
    get_low_inventory, get_recent_inventory_logs, get_pantry_profile,
)
from src.tools.sms_tool import send_sms
from src.tools.storage_tool import init_db

SYSTEM_PROMPT = """You are PantryPilot, an AI coordinator for food banks and community pantries.
You help by:
- Managing volunteer schedules via SMS (no app required)
- Tracking inventory levels and flagging shortages
- Sending shift reminders and weekly reports

Keep SMS replies under 160 characters. Be warm and community-focused."""

init_db()

pantry_agent = Agent(
    model=BEDROCK_MODEL_ID,
    system_prompt=SYSTEM_PROMPT,
    tools=[get_volunteer_by_phone, register_volunteer, get_open_shifts,
           book_shift, cancel_booking, get_volunteer_shifts,
           get_shifts_needing_volunteers, get_inventory, log_inventory_change,
           get_low_inventory, get_recent_inventory_logs, get_pantry_profile,
           send_sms]
)

runtime = AgentCoreRuntime(agent=pantry_agent)

if __name__ == "__main__":
    runtime.serve()
