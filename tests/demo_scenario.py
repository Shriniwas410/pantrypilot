"""
PantryPilot demo — runs full pipeline without real AWS/Twilio.

DEMO_MODE=1 DISABLE_SCHEDULER=1 python tests/demo_scenario.py
"""
import json, sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("DEMO_MODE","1")
os.environ.setdefault("DISABLE_SCHEDULER","1")

from src.tools.storage_tool import init_db, upsert_pantry_profile, upsert_inventory_item, create_shift
from src.models import PantryProfile, InventoryItem, Shift, Volunteer
from src.config import PANTRY_STAFF_PHONES

def seed():
    init_db()
    upsert_pantry_profile(PantryProfile(
        pantry_id="pantry_001", name="St. Mary's Food Pantry",
        address="123 Main St, Springfield", staff_phones=PANTRY_STAFF_PHONES))
    for item in [
        InventoryItem(item_id="item_001",name="Canned Goods",  unit="lbs",    current_qty=450,target_qty=500,category="protein"),
        InventoryItem(item_id="item_002",name="Fresh Produce", unit="lbs",    current_qty=40, target_qty=300,category="produce"),
        InventoryItem(item_id="item_005",name="Dairy",         unit="gallons",current_qty=4,  target_qty=30, category="dairy"),
    ]:
        upsert_inventory_item(item)
    create_shift(Shift(shift_id="shift_001",date="2026-08-16",start_time="09:00",
                       end_time="12:00",role="distribution",slots_total=4,slots_filled=2))
    print("✅ Seeded demo data")

SCENARIOS = [
    ("volunteer", "+15551001001", "What shifts are open this week?"),
    ("volunteer", "+15551001001", "I can help Saturday morning"),
    ("volunteer", "+15559999999", "Hi, I want to volunteer. My name is David Kim."),
    ("staff",     PANTRY_STAFF_PHONES[0], "Received 200lbs canned goods from Costco"),
    ("staff",     PANTRY_STAFF_PHONES[0], "We're almost out of fresh produce and dairy!"),
]

if __name__ == "__main__":
    seed()
    for sender_type, phone, msg in SCENARIOS:
        print(f"\n{'─'*60}\n[{sender_type.upper()}] {phone}: \"{msg}\"")
        if sender_type == "volunteer":
            from src.agents.volunteer_agent import handle_volunteer_sms
            result = handle_volunteer_sms(phone, msg)
        else:
            from src.agents.inventory_agent import handle_staff_inventory_sms
            result = handle_staff_inventory_sms(phone, msg)
        print(f"Result: {json.dumps(result, indent=2)}")

    print(f"\n{'─'*60}\nWeekly report…")
    from src.agents.report_agent import run_weekly_report
    print(json.dumps(run_weekly_report(), indent=2))
    print("\n✅ PantryPilot demo complete.")
