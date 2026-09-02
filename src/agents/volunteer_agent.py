"""
Volunteer Agent — handles ALL inbound SMS from volunteers.

Understands natural language. A 72-year-old volunteer who texts
"can I help saturday morning" gets the same experience as one who texts
"BOOK shift 2026-08-16 09:00". No app. No training. Just text.

Intents handled:
  - "I can do Saturday"         → book open shift
  - "What shifts are open?"     → list available
  - "Cancel my Saturday shift"  → cancel booking
  - "What am I signed up for?"  → show their bookings
  - Unknown phone               → welcome + register
"""
import json, logging
from strands import Agent
from src.agents.parsing import extract_agent_json
from src.config import BEDROCK_MODEL_ID, PANTRY_NAME, PANTRY_ADDRESS
from src.tools.sms_tool import send_sms
from src.tools.storage_tool import (
    get_volunteer_by_phone, register_volunteer,
    get_open_shifts, book_shift, cancel_booking,
    get_volunteer_shifts, get_pantry_profile,
)

logger = logging.getLogger("pantrypilot.volunteer")

SYSTEM_PROMPT = f"""You are PantryPilot, the volunteer coordinator for {PANTRY_NAME}.
You talk to volunteers entirely via SMS. They are regular people — often older adults,
not tech-savvy. Keep ALL responses under 160 characters when possible (one SMS).
Use simple, warm language. Never use jargon. Always sign off as "PantryPilot 🥫".

Your capabilities:
1. When a volunteer texts for the first time (get_volunteer_by_phone returns not_found):
   - Welcome them warmly
   - Ask for their name to register them
   - Register with register_volunteer
   - Then help with their original request

2. Answer "what shifts are open?" → call get_open_shifts, list clearly:
   Format: "Open: Sat Aug 16 9-12pm (2 spots), Tue Aug 19 9-12pm (1 spot)"

3. Book a shift: "I can do Saturday" or "sign me up for Tuesday" →
   - get_volunteer_by_phone to get their volunteer_id
   - get_open_shifts to find the matching shift
   - book_shift(volunteer_id, shift_id)
   - Reply: "✅ Booked! Sat Aug 16 9am-12pm at {PANTRY_ADDRESS}. Reply CANCEL to cancel. See you then!"

4. Cancel: "cancel my Saturday" →
   - get_volunteer_shifts to find their bookings
   - cancel_booking
   - Reply: "Got it, your Sat shift is cancelled. We'll miss you! Text anytime to rebook."

5. "What am I signed up for?" →
   - get_volunteer_shifts
   - List upcoming shifts clearly

IMPORTANT:
- Always get_volunteer_by_phone FIRST using the phone number provided
- If shift is full: "That shift is full! Here are open ones: [list]"
- Always send a reply via send_sms to the volunteer's phone
- Return JSON: {{"intent": "...", "action_taken": "...", "volunteer_id": "..."}}"""


def handle_volunteer_sms(from_phone: str, message: str) -> dict:
    """Route an inbound volunteer SMS through the Volunteer Agent."""
    from datetime import date
    today = date.today()
    agent = Agent(
        model=BEDROCK_MODEL_ID,
        tools=[send_sms, get_volunteer_by_phone, register_volunteer,
               get_open_shifts, book_shift, cancel_booking,
               get_volunteer_shifts, get_pantry_profile],
        system_prompt=SYSTEM_PROMPT,
    )
    prompt = f"""
    Today is {today.strftime('%A, %B %d, %Y')}. Use this to resolve weekday
    references ("Saturday" = the next Saturday on the calendar) and always
    state the correct weekday for a shift date in your reply.

    Inbound SMS from volunteer phone: {from_phone}
    Their message: "{message}"

    Handle this message end-to-end:
    1. Look up volunteer by phone
    2. Understand their intent
    3. Take appropriate action
    4. Send SMS reply to {from_phone}
    5. Return JSON with intent and action_taken
    """
    response = agent(prompt)
    text = str(response)
    parsed = extract_agent_json(text, required_keys=("intent",))
    return parsed or {"intent": "unknown", "action_taken": text}
