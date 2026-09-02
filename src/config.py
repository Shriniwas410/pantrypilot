import os
from dotenv import load_dotenv
load_dotenv()

BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")
AWS_REGION       = os.getenv("AWS_REGION", "us-east-1")
DEMO_MODE        = os.getenv("DEMO_MODE", "0") == "1"
SMS_LIVE         = os.getenv("SMS_LIVE", "0") == "1"
EMAIL_LIVE       = os.getenv("EMAIL_LIVE", "1") == "1"
LIVE_PHONE       = os.getenv("LIVE_PHONE") or os.getenv("FREELANCER_PHONE", "")
LIVE_EMAIL       = os.getenv("LIVE_EMAIL", "")
MOCK_PHONE       = "+15550101001"
MOCK_FROM_PHONE  = "+15550100000"
MOCK_EMAIL       = "volunteer@example.com"
MOCK_FROM_EMAIL  = "pantrypilot@demo.local"


def _digits_phone(phone: str) -> str:
    digits = "".join(c for c in str(phone or "") if c.isdigit())
    if len(digits) == 10:
        digits = "1" + digits
    return f"+{digits}" if digits else ""


def public_phone() -> str:
    return _digits_phone(MOCK_PHONE if DEMO_MODE else LIVE_PHONE)


def public_email() -> str:
    return MOCK_EMAIL if DEMO_MODE else LIVE_EMAIL


def public_from_phone() -> str:
    return MOCK_FROM_PHONE if DEMO_MODE else (TWILIO_FROM or MOCK_FROM_PHONE)


def public_from_email() -> str:
    return MOCK_FROM_EMAIL if DEMO_MODE else (FROM_EMAIL or MOCK_FROM_EMAIL)
STORAGE_BACKEND  = os.getenv("STORAGE_BACKEND", "local")
DYNAMODB_TABLE   = os.getenv("DYNAMODB_TABLE", "pantrypilot-events")

TWILIO_SID   = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM  = os.getenv("TWILIO_FROM_NUMBER", "+10000000000")

SMTP_HOST    = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT    = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER    = os.getenv("SMTP_USER", "") or LIVE_EMAIL
SMTP_PASS    = os.getenv("SMTP_PASS", "")
FROM_EMAIL   = os.getenv("FROM_EMAIL", "") or SMTP_USER or LIVE_EMAIL
FROM_NAME    = os.getenv("FROM_NAME", "PantryPilot")

PANTRY_NAME          = os.getenv("PANTRY_NAME", "St. Mary's Food Pantry")
PANTRY_ADDRESS       = os.getenv("PANTRY_ADDRESS", "123 Main St, Springfield")
PANTRY_STAFF_PHONES  = [p.strip() for p in os.getenv(
    "PANTRY_STAFF_PHONES", os.getenv("LIVE_PHONE", "")
).split(",") if p.strip()]

# Weekly report: Sunday 7pm
REPORT_DAY  = int(os.getenv("REPORT_DAY", "6"))
REPORT_HOUR = int(os.getenv("REPORT_HOUR", "19"))

# Shift reminder: day before, 5pm
REMINDER_HOUR = int(os.getenv("REMINDER_HOUR", "17"))
