"""PantryPilot data models."""
from __future__ import annotations
from datetime import datetime, date
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid


class ShiftStatus(str, Enum):
    OPEN        = "open"
    CONFIRMED   = "confirmed"
    CANCELLED   = "cancelled"
    COMPLETED   = "completed"


class InventoryLevel(str, Enum):
    CRITICAL = "critical"   # < 25% of target
    LOW      = "low"        # < 50% of target
    OK       = "ok"
    ABUNDANT = "abundant"   # > 120% of target


class Volunteer(BaseModel):
    volunteer_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    phone: str                      # primary key for inbound SMS routing
    skills: list[str] = []          # e.g. ["forklift", "spanish", "cooking"]
    languages: list[str] = ["english"]
    joined_at: datetime = Field(default_factory=datetime.utcnow)
    total_shifts: int = 0
    active: bool = True


class Shift(BaseModel):
    shift_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    date: str                       # ISO date: "2026-08-16"
    start_time: str                 # "09:00"
    end_time: str                   # "12:00"
    role: str                       # "distribution", "sorting", "intake"
    slots_total: int = 3
    slots_filled: int = 0
    volunteer_ids: list[str] = []
    status: ShiftStatus = ShiftStatus.OPEN
    notes: Optional[str] = None


class VolunteerShift(BaseModel):
    """Junction: one volunteer's booking for one shift."""
    booking_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    volunteer_id: str
    shift_id: str
    confirmed_at: datetime = Field(default_factory=datetime.utcnow)
    reminded: bool = False
    attended: Optional[bool] = None


class InventoryItem(BaseModel):
    item_id: str
    name: str                       # "Canned Goods", "Fresh Produce", "Bread"
    unit: str                       # "lbs", "boxes", "meals"
    current_qty: float = 0
    target_qty: float               # minimum stock target
    category: str                   # "protein", "produce", "grain", "dairy"


class InventoryLog(BaseModel):
    log_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    item_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    delta: float                    # positive = donation in, negative = distributed
    source: str                     # "Trader Joe's donation", "Saturday distribution"
    logged_by: str                  # staff phone or "auto"
    notes: Optional[str] = None


class PantryProfile(BaseModel):
    pantry_id: str
    name: str
    address: str
    staff_phones: list[str]
    operating_hours: str = "Tue/Thu 9am-12pm, Sat 9am-1pm"
    capacity_meals_per_week: int = 500
    founded: Optional[str] = None
    notes: Optional[str] = None
