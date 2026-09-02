"""PantryPilot Dashboard — FastAPI."""
import json, logging, os, sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from src.config import DEMO_MODE, PANTRY_STAFF_PHONES, LIVE_PHONE, LIVE_EMAIL, TWILIO_FROM, SMS_LIVE, EMAIL_LIVE, SMTP_PASS, MOCK_PHONE, public_phone, public_email, public_from_phone
from src.models import PantryProfile, InventoryItem, Shift, Volunteer
from src.phone import normalize_phone, phones_match
from src.tools.storage_tool import (
    init_db, upsert_pantry_profile, upsert_inventory_item,
    create_shift, get_all_volunteers, upsert_volunteer, DB_PATH,
    get_pantry_profile, _conn,
)
from src.tools.sms_tool import get_demo_log, log_inbound

logger = logging.getLogger("pantrypilot.dashboard")
app = FastAPI(title="PantryPilot", version="1.0.0")

TEMPLATE_DIR = Path(__file__).parent / "templates"
STATIC_DIR   = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATE_DIR)
TWIML = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


@app.on_event("startup")
async def startup():
    init_db()
    _seed_demo_data()
    _bind_live_contacts()
    if os.getenv("DISABLE_SCHEDULER") != "1":
        from src.scheduler import start_scheduler
        start_scheduler()


def _live_phone() -> str:
    return public_phone()


def _bind_live_contacts():
    live = _live_phone()
    if not live:
        logger.warning("No display phone configured")
        return
    raw = get_pantry_profile()
    if raw and "error" not in str(raw):
        pantry = PantryProfile.model_validate_json(raw)
        pantry.staff_phones = [live]
        upsert_pantry_profile(pantry)
    with _conn() as c:
        rows = c.execute("SELECT data FROM volunteers").fetchall()
    target = None
    first = None
    for r in rows:
        vol = Volunteer.model_validate_json(r["data"])
        if first is None:
            first = vol
        if vol.volunteer_id == "vol_001":
            target = vol
            break
    vol = target or first
    if vol:
        vol.phone = live
        upsert_volunteer(vol)
    logger.info("Contacts bound to %s", live)


def _seed_demo_data():
    """Idempotent top-up seeding, run at every startup.

    The original one-shot seed left week-old databases with expired shifts and
    a partial roster, which broke the live demo ("no open shifts"). Now the
    profile/inventory seed only fills gaps, and shifts are re-seeded on a
    rolling window so there are always upcoming open slots.
    """
    with _conn() as c:
        if c.execute("SELECT COUNT(*) FROM pantry_profiles").fetchone()[0] == 0:
            upsert_pantry_profile(PantryProfile(
                pantry_id="pantry_001",
                name="St. Mary's Food Pantry",
                address="123 Main St, Springfield",
                staff_phones=PANTRY_STAFF_PHONES,
                operating_hours="Tue/Thu 9am-12pm, Sat 9am-1pm",
                capacity_meals_per_week=600,
            ))
        if c.execute("SELECT COUNT(*) FROM inventory_items").fetchone()[0] == 0:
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

    _ensure_demo_volunteers()
    _ensure_upcoming_shifts()


def _ensure_demo_volunteers():
    vols = [
        Volunteer(volunteer_id="vol_001", name="Margaret Wilson",    phone=_live_phone() or MOCK_PHONE, total_shifts=12),
        Volunteer(volunteer_id="vol_002", name="Robert Chen",        phone="+15551002002", total_shifts=5, languages=["english","mandarin"]),
        Volunteer(volunteer_id="vol_003", name="Carmen Rodriguez",   phone="+15551003003", total_shifts=28, languages=["english","spanish"]),
        Volunteer(volunteer_id="vol_004", name="James Thompson",     phone="+15551004004", total_shifts=3),
    ]
    with _conn() as c:
        for v in vols:
            c.execute("INSERT OR IGNORE INTO volunteers VALUES (?,?,?)",
                      (v.volunteer_id, v.phone, v.model_dump_json()))


def _ensure_upcoming_shifts():
    """Guarantee Tue/Thu/Sat shifts exist for the next two weeks."""
    from datetime import date, timedelta
    today = date.today()
    roles = ["distribution", "sorting", "intake"]
    with _conn() as c:
        existing_dates = {r["date"] for r in c.execute("SELECT date FROM shifts").fetchall()}
    created = 0
    slot_pattern = 0
    for offset in range(1, 15):
        day = today + timedelta(days=offset)
        if day.weekday() not in (1, 3, 5):  # Tue, Thu, Sat
            continue
        iso = day.isoformat()
        slot_pattern += 1
        if iso in existing_dates:
            continue
        create_shift(Shift(
            shift_id=f"shift_{iso}",
            date=iso,
            start_time="09:00", end_time="12:00",
            role=roles[slot_pattern % 3],
            slots_total=4,
            slots_filled=slot_pattern % 3,
            volunteer_ids=[],
        ))
        created += 1
    if created:
        logger.info("Seeded %d upcoming shifts.", created)


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(request, "index.html", {
        "demo": DEMO_MODE,
        "live": True,
        "pantry_name": os.getenv("PANTRY_NAME", "St. Mary's Food Pantry"),
        "live_phone": public_phone(),
        "live_email": public_email(),
        "twilio_from": public_from_phone(),
        "sms_live": SMS_LIVE,
        "email_live": EMAIL_LIVE,
        "email_configured": bool(SMTP_PASS),
    })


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


@app.get("/api/inventory-logs")
async def inventory_logs(days: int = 14):
    from src.tools.storage_tool import get_recent_inventory_logs
    return json.loads(get_recent_inventory_logs(days))


@app.post("/api/demo/sms")
async def demo_sms(req: DemoSMSRequest):
    """Simulate an inbound SMS for demo."""
    try:
        log_inbound(req.from_phone, req.message)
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


@app.post("/api/email/test")
async def email_test():
    from src.tools.sms_tool import send_sms
    live = _live_phone() or "staff"
    return JSONResponse(json.loads(send_sms(live, "PantryPilot live email test. Agents are on Bedrock; SMS stays in the dashboard.")))  # type: ignore[arg-type]


@app.post("/api/sms/prompt")
async def sms_prompt(request: Request):
    """Text the live phone a starter prompt so the person can reply for real."""
    body = {}
    try:
        body = await request.json()
    except Exception:
        body = {}
    kind = (body.get("kind") or "volunteer").lower()
    live = _live_phone()
    if not live:
        return JSONResponse({"error": "LIVE_PHONE not set"}, status_code=400)
    from src.tools.sms_tool import send_sms
    if kind == "staff":
        msg = ("PantryPilot staff line: text donations or counts like "
               "'Received 300lbs canned goods from Trader Joe's' or "
               "'How much fresh produce do we have?'")
    else:
        msg = ("PantryPilot: text 'What shifts are open this week?' or "
               "'I can help Saturday morning' to book a slot.")
    return JSONResponse(json.loads(send_sms(live, msg)))  # type: ignore[arg-type]


@app.post("/api/demo/report")
async def demo_report():
    """Trigger the weekly ops report agent."""
    from src.agents.report_agent import run_weekly_report
    try:
        return run_weekly_report()
    except Exception as exc:
        logger.error(f"Report failed: {exc}", exc_info=True)
        return {"error": str(exc)}


# ── Twilio webhook ─────────────────────────────────────────────────────────────

@app.post("/webhook/sms")
async def sms_webhook(request: Request):
    form = await request.form()
    from_phone = form.get("From", "")
    body = form.get("Body", "").strip()
    log_inbound(from_phone, body)
    role = (request.query_params.get("role") or "").lower()
    is_staff = any(phones_match(from_phone, p) for p in PANTRY_STAFF_PHONES) or phones_match(from_phone, _live_phone())
    if role == "volunteer":
        is_staff = False
    elif role == "staff":
        is_staff = True
    if is_staff:
        from src.agents.inventory_agent import handle_staff_inventory_sms
        handle_staff_inventory_sms(from_phone, body)
    else:
        from src.agents.volunteer_agent import handle_volunteer_sms
        handle_volunteer_sms(from_phone, body)
    return Response(content=TWIML, media_type="application/xml")
