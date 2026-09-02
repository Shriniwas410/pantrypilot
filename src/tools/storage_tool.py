"""
Storage layer — SQLite locally, DynamoDB in production.
All Strands @tool functions agents can call.
"""
import json, sqlite3, uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from strands import tool
from src.models import Volunteer, Shift, VolunteerShift, InventoryItem, InventoryLog, PantryProfile
from src.phone import normalize_phone, phones_match

DB_PATH = Path(__file__).parent.parent.parent / "pantrypilot.db"


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS pantry_profiles (
            pantry_id TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS volunteers (
            volunteer_id TEXT PRIMARY KEY, phone TEXT UNIQUE NOT NULL, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS shifts (
            shift_id TEXT PRIMARY KEY, date TEXT NOT NULL, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS volunteer_shifts (
            booking_id TEXT PRIMARY KEY, volunteer_id TEXT, shift_id TEXT,
            confirmed_at TEXT, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS inventory_items (
            item_id TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS inventory_logs (
            log_id TEXT PRIMARY KEY, item_id TEXT, timestamp TEXT, data TEXT NOT NULL);
        """)


# ── Volunteer tools ───────────────────────────────────────────────────────────

@tool
def get_volunteer_by_phone(phone: str) -> str:
    """Look up a volunteer by their phone number. Returns their profile JSON or error."""
    want = normalize_phone(phone)
    with _conn() as c:
        row = c.execute("SELECT data FROM volunteers WHERE phone=?", (phone,)).fetchone()
        if not row:
            row = c.execute("SELECT data FROM volunteers WHERE phone=?", (want,)).fetchone()
        if not row:
            for r in c.execute("SELECT data FROM volunteers").fetchall():
                data = json.loads(r["data"])
                if phones_match(data.get("phone", ""), want):
                    return r["data"]
            return json.dumps({"error": "not_found", "phone": phone})
    return row["data"]


@tool
def register_volunteer(phone: str, name: str, languages: str = "english") -> str:
    """
    Register a new volunteer. Called when an unknown phone texts in.
    languages: comma-separated list, e.g. 'english,spanish'
    Returns the new volunteer_id.
    """
    vol = Volunteer(
        phone=normalize_phone(phone), name=name,
        languages=[l.strip() for l in languages.split(",") if l.strip()])
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO volunteers VALUES (?,?,?)",
                  (vol.volunteer_id, phone, vol.model_dump_json()))
    return json.dumps({"volunteer_id": vol.volunteer_id, "status": "registered"})


@tool
def get_open_shifts(days_ahead: int = 14) -> str:
    """
    Return all open shifts in the next N days with available slots.
    Agents call this to answer 'what shifts are open?' queries.
    """
    since = datetime.utcnow().date().isoformat()
    until = (datetime.utcnow().date() + timedelta(days=days_ahead)).isoformat()
    with _conn() as c:
        rows = c.execute(
            "SELECT data FROM shifts WHERE date>=? AND date<=? ORDER BY date",
            (since, until)).fetchall()
    shifts = [json.loads(r["data"]) for r in rows]
    open_shifts = [s for s in shifts if s["slots_filled"] < s["slots_total"]]
    return json.dumps(open_shifts)


@tool
def book_shift(volunteer_id: str, shift_id: str) -> str:
    """
    Book a volunteer into a shift. Fails if shift is full.
    Returns booking_id or error.
    """
    with _conn() as c:
        row = c.execute("SELECT data FROM shifts WHERE shift_id=?", (shift_id,)).fetchone()
        if not row:
            return json.dumps({"error": "shift_not_found"})
        shift = Shift.model_validate_json(row["data"])
        if shift.slots_filled >= shift.slots_total:
            return json.dumps({"error": "shift_full"})
        # Check not already booked
        existing = c.execute(
            "SELECT 1 FROM volunteer_shifts WHERE volunteer_id=? AND shift_id=?",
            (volunteer_id, shift_id)).fetchone()
        if existing:
            return json.dumps({"error": "already_booked"})
        booking = VolunteerShift(volunteer_id=volunteer_id, shift_id=shift_id)
        shift.volunteer_ids.append(volunteer_id)
        shift.slots_filled += 1
        if shift.slots_filled >= shift.slots_total:
            shift.status = "confirmed"
        c.execute("UPDATE shifts SET data=? WHERE shift_id=?",
                  (shift.model_dump_json(), shift_id))
        c.execute("INSERT INTO volunteer_shifts VALUES (?,?,?,?,?)",
                  (booking.booking_id, volunteer_id, shift_id,
                   booking.confirmed_at.isoformat(), booking.model_dump_json()))
    return json.dumps({"booking_id": booking.booking_id, "status": "booked",
                       "shift_date": shift.date, "shift_time": shift.start_time})


@tool
def cancel_booking(volunteer_id: str, shift_id: str) -> str:
    """Cancel a volunteer's booking for a shift."""
    with _conn() as c:
        row = c.execute("SELECT data FROM shifts WHERE shift_id=?", (shift_id,)).fetchone()
        if not row:
            return json.dumps({"error": "shift_not_found"})
        shift = Shift.model_validate_json(row["data"])
        if volunteer_id in shift.volunteer_ids:
            shift.volunteer_ids.remove(volunteer_id)
            shift.slots_filled = max(0, shift.slots_filled - 1)
            shift.status = "open"
        c.execute("UPDATE shifts SET data=? WHERE shift_id=?",
                  (shift.model_dump_json(), shift_id))
        c.execute("DELETE FROM volunteer_shifts WHERE volunteer_id=? AND shift_id=?",
                  (volunteer_id, shift_id))
    return json.dumps({"status": "cancelled"})


@tool
def get_volunteer_shifts(volunteer_id: str) -> str:
    """Return all upcoming shifts for a volunteer."""
    since = datetime.utcnow().date().isoformat()
    with _conn() as c:
        bookings = c.execute(
            "SELECT shift_id FROM volunteer_shifts WHERE volunteer_id=?",
            (volunteer_id,)).fetchall()
        shift_ids = [b["shift_id"] for b in bookings]
    if not shift_ids:
        return json.dumps([])
    results = []
    with _conn() as c:
        for sid in shift_ids:
            row = c.execute("SELECT data FROM shifts WHERE shift_id=? AND date>=?",
                            (sid, since)).fetchone()
            if row:
                results.append(json.loads(row["data"]))
    return json.dumps(results)


@tool
def get_shifts_needing_volunteers(days_ahead: int = 7) -> str:
    """Return shifts that still have open slots in the next N days — for staff alerts."""
    data = json.loads(get_open_shifts(days_ahead))
    understaffed = [s for s in data if s["slots_filled"] < s["slots_total"]]
    return json.dumps(understaffed)


# ── Inventory tools ───────────────────────────────────────────────────────────

@tool
def get_inventory() -> str:
    """Return current inventory levels for all items."""
    with _conn() as c:
        rows = c.execute("SELECT data FROM inventory_items").fetchall()
    return json.dumps([json.loads(r["data"]) for r in rows])


@tool
def log_inventory_change(item_id: str, delta: float, source: str, logged_by: str,
                          notes: str = "") -> str:
    """
    Record an inventory change.
    delta > 0: donation received. delta < 0: distributed/consumed.
    source: who donated or what event distributed.
    Returns new quantity.
    """
    with _conn() as c:
        row = c.execute("SELECT data FROM inventory_items WHERE item_id=?",
                        (item_id,)).fetchone()
        if not row:
            return json.dumps({"error": "item_not_found"})
        item = InventoryItem.model_validate_json(row["data"])
        item.current_qty = max(0, item.current_qty + delta)
        log = InventoryLog(item_id=item_id, delta=delta, source=source,
                           logged_by=logged_by, notes=notes or None)
        c.execute("UPDATE inventory_items SET data=? WHERE item_id=?",
                  (item.model_dump_json(), item_id))
        c.execute("INSERT INTO inventory_logs VALUES (?,?,?,?)",
                  (log.log_id, item_id, log.timestamp.isoformat(), log.model_dump_json()))
    level = _inventory_level(item)
    return json.dumps({"new_qty": item.current_qty, "unit": item.unit,
                       "level": level, "item": item.name})


def _inventory_level(item: InventoryItem) -> str:
    ratio = item.current_qty / max(item.target_qty, 1)
    if ratio < 0.25: return "critical"
    if ratio < 0.50: return "low"
    if ratio > 1.20: return "abundant"
    return "ok"


@tool
def get_low_inventory() -> str:
    """Return items at critical or low levels — triggers staff alert."""
    items = json.loads(get_inventory())
    low = []
    for i in items:
        item = InventoryItem(**i)
        level = _inventory_level(item)
        if level in ("critical", "low"):
            low.append({**i, "level": level,
                        "pct": round(item.current_qty / max(item.target_qty, 1) * 100)})
    return json.dumps(low)


@tool
def get_pantry_profile() -> str:
    """Return the pantry's profile (name, address, hours, staff)."""
    with _conn() as c:
        row = c.execute("SELECT data FROM pantry_profiles LIMIT 1").fetchone()
    return row["data"] if row else json.dumps({"error": "no_profile"})


@tool
def get_recent_inventory_logs(days: int = 7) -> str:
    """Return inventory logs from the last N days for weekly reporting."""
    since = (datetime.utcnow() - timedelta(days=days)).isoformat()
    with _conn() as c:
        rows = c.execute(
            "SELECT data FROM inventory_logs WHERE timestamp>=? ORDER BY timestamp DESC",
            (since,)).fetchall()
    return json.dumps([json.loads(r["data"]) for r in rows])


# ── Direct helpers (not Strands tools) ───────────────────────────────────────

def upsert_pantry_profile(profile: PantryProfile) -> None:
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO pantry_profiles VALUES (?,?)",
                  (profile.pantry_id, profile.model_dump_json()))


def upsert_inventory_item(item: InventoryItem) -> None:
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO inventory_items VALUES (?,?)",
                  (item.item_id, item.model_dump_json()))


def create_shift(shift: Shift) -> None:
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO shifts VALUES (?,?,?)",
                  (shift.shift_id, shift.date, shift.model_dump_json()))


def upsert_volunteer(vol: Volunteer) -> None:
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO volunteers VALUES (?,?,?)",
                  (vol.volunteer_id, vol.phone, vol.model_dump_json()))


def get_all_volunteers() -> list[Volunteer]:
    with _conn() as c:
        rows = c.execute("SELECT data FROM volunteers WHERE json_extract(data,'$.active')=1").fetchall()
    return [Volunteer.model_validate_json(r["data"]) for r in rows]


def get_tomorrows_shifts() -> list[Shift]:
    tomorrow = (datetime.utcnow().date() + timedelta(days=1)).isoformat()
    with _conn() as c:
        rows = c.execute("SELECT data FROM shifts WHERE date=?", (tomorrow,)).fetchall()
    return [Shift.model_validate_json(r["data"]) for r in rows]


def get_volunteers_for_shift(shift_id: str) -> list[Volunteer]:
    with _conn() as c:
        rows = c.execute(
            "SELECT v.data FROM volunteer_shifts vs JOIN volunteers v ON vs.volunteer_id=v.volunteer_id WHERE vs.shift_id=?",
            (shift_id,)).fetchall()
    return [Volunteer.model_validate_json(r["data"]) for r in rows]
