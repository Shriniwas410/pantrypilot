"""SMS tool — dashboard thread always. Live copy via email; Twilio only if SMS_LIVE=1."""
import json, logging
from datetime import datetime
from strands import tool
from src.config import (
    DEMO_MODE, SMS_LIVE, EMAIL_LIVE, TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM,
    LIVE_EMAIL, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, FROM_EMAIL, FROM_NAME,
    MOCK_PHONE, public_phone, public_from_phone, public_email, public_from_email,
)
from src.mailer import send_smtp_email
from src.phone import is_placeholder_phone, normalize_phone, trial_safe_body

logger = logging.getLogger("pantrypilot.sms")
_demo_log: list[dict] = []


def _append_log(to_phone: str, message: str, direction: str = "out",
                from_phone: str | None = None, status: str = "logged") -> dict:
    if DEMO_MODE:
        to_phone = public_phone() if direction == "out" else public_from_phone()
        from_phone = public_from_phone() if direction == "out" else public_phone()
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "to": to_phone,
        "from": from_phone or public_from_phone(),
        "message": message,
        "direction": direction,
        "status": status,
        "sid": f"SMS_{len(_demo_log):04d}",
    }
    _demo_log.append(entry)
    return entry


def log_inbound(from_phone: str, message: str) -> dict:
    entry = _append_log(TWILIO_FROM, message, direction="in", from_phone=from_phone, status="received")
    entry["preview"] = {
        "sms": {
            "from": public_phone() if DEMO_MODE else from_phone,
            "to": public_from_phone(),
            "body": message,
        },
    }
    return entry


def _attach_preview(entry: dict, to_phone: str, message: str) -> None:
    first = (message or "").strip().split("\n")[0][:80]
    entry["preview"] = {
        "sms": {
            "from": public_from_phone(),
            "to": public_phone() if DEMO_MODE else to_phone,
            "body": trial_safe_body(message) or message,
        },
        "email": {
            "from_name": FROM_NAME,
            "from_email": public_from_email(),
            "to": public_email() or "staff@example.com",
            "subject": first or "PantryPilot update",
            "body": message,
        },
    }


def _email_copy(subject: str, body: str) -> dict:
    if not EMAIL_LIVE:
        return {"status": "skipped", "error": "email_disabled"}
    return send_smtp_email(
        host=SMTP_HOST, port=SMTP_PORT, user=SMTP_USER, password=SMTP_PASS,
        from_email=FROM_EMAIL, from_name=FROM_NAME,
        to_address=LIVE_EMAIL, subject=subject, body=body,
    )


@tool
def send_sms(to_phone: str, message: str) -> str:
    """Notify a volunteer or staff. Logged with SMS + email previews. Demo mode never calls Twilio or SMTP."""
    message = (message or "").replace("\\n", "\n")
    to_phone = normalize_phone(to_phone)
    entry = _append_log(to_phone, message, direction="out")
    _attach_preview(entry, to_phone, message)

    if DEMO_MODE or not SMS_LIVE:
        if DEMO_MODE or not EMAIL_LIVE:
            logger.info("[DEMO SMS → %s] %s", to_phone, message)
            entry["status"] = "demo_sent"
            entry["channel"] = "demo"
            return json.dumps({"status": "demo_sent", "channel": "demo",
                               "message_sid": entry["sid"], "preview": entry["preview"]})

    if SMS_LIVE and not is_placeholder_phone(to_phone):
        try:
            from twilio.rest import Client
            msg = Client(TWILIO_SID, TWILIO_TOKEN).messages.create(
                body=trial_safe_body(message), from_=TWILIO_FROM, to=to_phone)
            entry["sid"] = msg.sid
            entry["status"] = "sent"
            entry["channel"] = "sms"
            return json.dumps({"status": "sent", "channel": "sms", "message_sid": msg.sid})
        except Exception as exc:
            logger.error("SMS send failed: %s", exc)
            entry["status"] = "error"
            entry["error"] = str(exc)
    mail = _email_copy(f"PantryPilot → {to_phone}", message)
    entry["channel"] = "email"
    entry["email"] = mail
    if mail.get("status") == "sent":
        entry["status"] = "sent"
        return json.dumps({"status": "sent", "channel": "email", "to": LIVE_EMAIL,
                           "message_sid": entry["sid"]})
    if DEMO_MODE or mail.get("error") == "email_not_configured":
        logger.info("[DEMO SMS → %s] %s", to_phone, message)
        entry["status"] = "demo_sent"
        return json.dumps({"status": "demo_sent", "channel": "sms_demo",
                           "message_sid": entry["sid"], "email": mail})
    entry["status"] = "error"
    return json.dumps({"status": "error", "channel": "email", **mail})


@tool
def send_bulk_sms(phones: str, message: str) -> str:
    results = []
    for phone in [p.strip() for p in phones.split(",") if p.strip()]:
        results.append({"phone": phone, **json.loads(send_sms(phone, message))})
    return json.dumps(results)


def get_demo_log() -> list[dict]:
    return list(reversed(_demo_log))
