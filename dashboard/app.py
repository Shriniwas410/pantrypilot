"""PantryPilot Dashboard — FastAPI."""
import json, logging, os, sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from src.config import DEMO_MODE, PANTRY_STAFF_PHONES
from src.models import PantryProfile, InventoryItem, Shift, Volunteer
from src.tools.storage_tool import (
    init_db, upsert_pantry_profile, upsert_inventory_item,
    create_shift, get_all_volunteers, DB_PATH,
)
from src.tools.sms_tool import get_demo_log

logger = logging.getLogger("pantrypilot.dashboard")
app = FastAPI(title="PantryPilot", version="1.0.0")

TEMPLATE_DIR = Path(__file__).parent / "templates"
STATIC_DIR   = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATE_DIR)


@app.on_event("startup")
async def startup():
    init_db()
    _seed_demo_data()
    if os.getenv("DISABLE_SCHEDULER") != "1":
        from src.scheduler import start_scheduler
        start_scheduler()


def _seed_demo_data():
    from src.tools.storage_tool import _conn
    with _conn() as c:
        if c.execute("SELECT COUNT(*) FROM pantry_profiles").fetchone()[0] > 0:
            return

    upsert_pantry_profile(PantryProfile(
        pantry_id="pantry_001",
        name="St. Mary's Food Pantry",
        address="123 Main St, Springfield",
        staff_phones=PANTRY_STAFF_PHONES,
        operating_hours="Tue/Thu 9am-12pm, Sat 9am-1pm",
        capacity_meals_per_week=600,
    ))

    # Inventory items
    items = [
        InventoryItem(item_id="item_001", name="Canned Goods",   unit="lbs",    current_qty=450,  target_qty=500, category="protein"),
        InventoryItem(item_id="item_002", name="Fresh Produce",  unit="lbs",    current_qty=80,   target_qty=300, category="produce"),
        InventoryItem(item_id="item_003", name="Bread & Bakery", unit="loaves", current_qty=45,   target_qty=60,  category="grain"),
        InventoryItem(item_id="item_004", name="Protein",        unit="lbs",    current_qty=120,  target_qty=200, category="protein"),
        InventoryItem(item_id="item_005", name="Dairy",          unit="gallons",current_qty=8,    target_qty=30,  category="dairy"),
        InventoryItem(item_id="item_006", name="Dry Goods",      unit="lbs",    current_qty=380,  target_qty=400, category="grain"),
        InventoryItem(item_id="item_007", name="Personal Care",  unit="boxes",  current_qty=25,   target_qty=50,  category="hygiene"),
    ]
    for item in items:
        upsert_inventory_item(item)

    # Shifts for next 2 weeks
    from datetime import date, timedelta
    today = date.today()
    roles = ["distribution", "sorting", "intake"]
    shift_dates = []
    for i in range(14):
        d = today + timedelta(days=i+1)
        if d.weekday() in (1, 3, 5):  # Tue, Thu, Sat
            shift_dates.append(d.isoformat())
    for i, sd in enumerate(shift_dates[:8]):
        create_shift(Shift(
            shift_id=f"shift_{i+1:03d}",
            date=sd,
            start_time="09:00", end_time="12:00",
            role=roles[i % 3],
            slots_total=4,
            slots_filled=i % 3,
            volunteer_ids=[],
        ))

    # Demo volunteers
    from src.tools.storage_tool import _conn
    vols = [
        Volunteer(volunteer_id="vol_001", name="Margaret Wilson",    phone="+15551001001", total_shifts=12),
        Volunteer(volunteer_id="vol_002", name="Robert Chen",        phone="+15551002002", total_shifts=5, languages=["english","mandarin"]),
        Volunteer(volunteer_id="vol_003", name="Carmen Rodriguez",   phone="+15551003003", total_shifts=28, languages=["english","spanish"]),
        Volunteer(volunteer_id="vol_004", name="James Thompson",     phone="+15551004004", total_shifts=3),
    ]
    with _conn() as c:
        for v in vols:
            c.execute("INSERT OR IGNORE INTO volunteers VALUES (?,?,?)",
                      (v.volunteer_id, v.phone, v.model_dump_json()))
    logger.info("Demo data seeded.")


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(request, "index.html", {"demo": DEMO_MODE})


# ── API ───────────────────────────────────────────────────────────────────────

@app.get("/api/inventory")
async def inventory():
    from src.tools.storage_tool import get_inventory
    return json.loads(get_inventory())


@app.get("/api/shifts")
async def shifts(days: int = 14):
    from src.tools.storage_tool import get_open_shifts
    return json.loads(get_open_shifts(days))


@app.get("/api/volunteers")
async def volunteers():
    return [v.model_dump() for v in get_all_volunteers()]


@app.get("/api/sms-log")
async def sms_log():
    return get_demo_log()


@app.get("/api/report")
async def report():
    from src.agents.report_agent import get_last_report
    return get_last_report()


class DemoSMSRequest(BaseModel):
    from_phone: str
    message: str
    sender_type: str = "volunteer"  # "volunteer" or "staff"


@app.post("/api/demo/sms")
async def demo_sms(req: DemoSMSRequest):
    """Simulate an inbound SMS for demo."""
    try:
        if req.sender_type == "staff":
            from src.agents.inventory_agent import handle_staff_inventory_sms
            result = handle_staff_inventory_sms(req.from_phone, req.message)
        else:
            from src.agents.volunteer_agent import handle_volunteer_sms
            result = handle_volunteer_sms(req.from_phone, req.message)
        return result
    except Exception as exc:
        logger.error(f"Demo SMS failed: {exc}", exc_info=True)
        return {"error": str(exc)}


# ── Twilio webhook ─────────────────────────────────────────────────────────────

@app.post("/webhook/sms")
async def sms_webhook(request: Request):
    form = await request.form()
    from_phone = form.get("From", "")
    body = form.get("Body", "").strip()
    is_staff = from_phone in PANTRY_STAFF_PHONES
    if is_staff:
        from src.agents.inventory_agent import handle_staff_inventory_sms
        result = handle_staff_inventory_sms(from_phone, body)
    else:
        from src.agents.volunteer_agent import handle_volunteer_sms
        result = handle_volunteer_sms(from_phone, body)
    return JSONResponse(result)
