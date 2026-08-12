"""
Inventory Agent — handles inbound staff SMS about donations and distributions.

Staff texts naturally:
  "Received 200lbs canned goods from Trader Joe's"
  "Distributed 150 meals this morning"
  "How much bread do we have?"
  "We're out of fresh produce"

Agent parses, logs, and alerts if inventory hits critical levels.
"""
import json, logging
from strands import Agent
from src.config import BEDROCK_MODEL_ID, PANTRY_STAFF_PHONES
from src.tools.sms_tool import send_sms, send_bulk_sms
from src.tools.storage_tool import (
    get_inventory, log_inventory_change,
    get_low_inventory, get_pantry_profile,
)

logger = logging.getLogger("pantrypilot.inventory")

# Map natural language to item_ids (populated from seed data)
INVENTORY_CONTEXT = """
Known inventory items:
- item_001: Canned Goods (lbs)
- item_002: Fresh Produce (lbs)
- item_003: Bread & Bakery (loaves)
- item_004: Protein (lbs) — meat, beans, eggs
- item_005: Dairy (gallons)
- item_006: Dry Goods (lbs) — rice, pasta, flour
- item_007: Personal Care (boxes) — hygiene items
"""

SYSTEM_PROMPT = f"""You are PantryPilot's inventory manager for a food bank.
Staff text you about donations received and food distributed.
Keep all replies under 160 characters. Warm and practical tone.

{INVENTORY_CONTEXT}

Intents:
1. Donation received: "received 200lbs canned goods from Trader Joe's"
   → log_inventory_change(item_id="item_001", delta=+200, source="Trader Joe's", logged_by=<staff_phone>)
   → Reply: "✅ Logged: +200lbs Canned Goods. Total now: Xlbs. 🥫"
   → If after logging the item is still critical/low: alert ALL staff via send_bulk_sms

2. Distribution: "distributed 150 meals" or "gave out 50lbs produce today"
   → log_inventory_change with negative delta
   → Reply: "✅ Logged: -50lbs Produce. Xbs remaining."
   → If now critical: IMMEDIATELY alert all staff

3. Status check: "how much bread do we have?" / "inventory check"
   → get_inventory, summarize clearly:
   Format: "🥫 Inventory: Canned 450lbs✅ Produce 20lbs⚠️ Bread 8 loaves🔴"
   Legend: ✅=ok ⚠️=low 🔴=critical

4. If item unclear: ask for clarification — reply to staff phone

Return JSON: {{"intent": "...", "item": "...", "delta": N, "new_qty": N, "alert_sent": bool}}"""


def handle_staff_inventory_sms(from_phone: str, message: str) -> dict:
    """Process a staff inventory update or query."""
    agent = Agent(
        model=BEDROCK_MODEL_ID,
        tools=[send_sms, send_bulk_sms, get_inventory,
               log_inventory_change, get_low_inventory, get_pantry_profile],
        system_prompt=SYSTEM_PROMPT,
    )
    staff_phones_str = ",".join(PANTRY_STAFF_PHONES)
    prompt = f"""
    Staff phone: {from_phone}
    All staff phones for alerts: {staff_phones_str}
    Staff message: "{message}"

    Process this message:
    1. Understand what they're reporting (donation in / distribution out / query)
    2. Log the inventory change
    3. Reply to {from_phone} confirming what was logged
    4. If any item is now critical or low, alert all staff: {staff_phones_str}
    5. Return JSON with intent, item, delta, new_qty, alert_sent
    """
    response = agent(prompt)
    try:
        text = str(response)
        start, end = text.rfind("{"), text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except Exception:
        pass
    return {"intent": "unknown", "action_taken": str(response)}


def run_low_inventory_check() -> dict:
    """Scheduled daily check — alerts staff if anything is critical."""
    agent = Agent(
        model=BEDROCK_MODEL_ID,
        tools=[send_bulk_sms, get_inventory, get_low_inventory, get_pantry_profile],
        system_prompt="You are PantryPilot. Check inventory and alert staff if critical items exist.",
    )
    staff_str = ",".join(PANTRY_STAFF_PHONES)
    prompt = f"""
    Run daily inventory check.
    1. get_low_inventory to see what's critical or low
    2. If any critical items: send_bulk_sms to {staff_str} with a clear alert
       Format: "⚠️ PantryPilot Alert: Low stock — Produce 15lbs🔴 Dairy 2gal⚠️. Reorder needed."
    3. If all OK: no SMS needed
    4. Return JSON: {{"critical_count": N, "low_count": N, "alert_sent": bool}}
    """
    response = agent(prompt)
    try:
        text = str(response)
        start, end = text.rfind("{"), text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except Exception:
        pass
    return {"alert_sent": False}
