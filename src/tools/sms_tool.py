"""SMS tool — identical pattern to CarePilot."""
import json, logging
from datetime import datetime
from strands import tool
from src.config import DEMO_MODE, TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM

logger = logging.getLogger("pantrypilot.sms")
_demo_log: list[dict] = []


@tool
def send_sms(to_phone: str, message: str) -> str:
    """Send an SMS to a phone number. In DEMO_MODE logs to console."""
    if DEMO_MODE:
        entry = {"timestamp": datetime.utcnow().isoformat(), "to": to_phone,
                 "message": message, "sid": f"DEMO_{len(_demo_log):04d}"}
        _demo_log.append(entry)
        logger.info(f"[DEMO SMS → {to_phone}] {message}")
        return json.dumps({"status": "demo_sent", "message_sid": entry["sid"]})
    try:
        from twilio.rest import Client
        msg = Client(TWILIO_SID, TWILIO_TOKEN).messages.create(
            body=message, from_=TWILIO_FROM, to=to_phone)
        return json.dumps({"status": "sent", "message_sid": msg.sid})
    except Exception as exc:
        logger.error(f"SMS send failed: {exc}")
        return json.dumps({"status": "error", "error": str(exc)})


@tool
def send_bulk_sms(phones: str, message: str) -> str:
    """Send same SMS to multiple comma-separated phone numbers."""
    results = []
    for phone in [p.strip() for p in phones.split(",") if p.strip()]:
        results.append({"phone": phone, **json.loads(send_sms(phone, message))})
    return json.dumps(results)


def get_demo_log() -> list[dict]:
    return list(reversed(_demo_log))
