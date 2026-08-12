import os
from dotenv import load_dotenv
load_dotenv()

BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")
AWS_REGION       = os.getenv("AWS_REGION", "us-east-1")
DEMO_MODE        = os.getenv("DEMO_MODE", "1") == "1"
STORAGE_BACKEND  = os.getenv("STORAGE_BACKEND", "local")
DYNAMODB_TABLE   = os.getenv("DYNAMODB_TABLE", "pantrypilot-events")

TWILIO_SID   = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM  = os.getenv("TWILIO_FROM_NUMBER", "+10000000000")

PANTRY_NAME          = os.getenv("PANTRY_NAME", "St. Mary's Food Pantry")
PANTRY_ADDRESS       = os.getenv("PANTRY_ADDRESS", "123 Main St, Springfield")
PANTRY_STAFF_PHONES  = [p.strip() for p in os.getenv("PANTRY_STAFF_PHONES", "+15559876543").split(",")]

# Weekly report: Sunday 7pm
REPORT_DAY  = int(os.getenv("REPORT_DAY", "6"))
REPORT_HOUR = int(os.getenv("REPORT_HOUR", "19"))

# Shift reminder: day before, 5pm
REMINDER_HOUR = int(os.getenv("REMINDER_HOUR", "17"))
