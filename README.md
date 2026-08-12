# PantryPilot 🥫

> SMS-native AI agents that run food bank operations — no app, no login, just text.

Built with **AWS Strands Agents SDK** + **Claude Haiku 4.5 on Bedrock** for the [Agents for Humans Hackathon](https://agentsforhumans.devpost.com/) — **Good Neighbor Agents** track.

## What It Does

PantryPilot lets food bank volunteers and staff manage operations entirely over SMS. No app to install, no password to remember. Text to check shifts, sign up, cancel, log inventory — and an AI agent handles it.

| Who | What they can do via SMS |
|---|---|
| **Volunteers** | Check open shifts, sign up, cancel, ask "what am I scheduled for?" |
| **New volunteers** | Register by texting "Hi I'd like to volunteer" |
| **Staff** | Log donations received, distributions made, query current stock levels |
| **Auto-alerts** | Low-stock items trigger outbound volunteer outreach automatically |

## Architecture

```
Volunteer / Staff (SMS)
        ↓
Twilio webhook → FastAPI  (port 8011)
        ↓
┌──────────────────────────────────────────┐
│  AWS Strands Agents SDK                  │
│  ├── VolunteerAgent  (shifts + roster)   │
│  ├── InventoryAgent  (stock tracking)    │
│  └── ReportAgent     (summaries)         │
└──────────────────────────────────────────┘
        ↓
@tool layer: SQLite / DynamoDB · Twilio SMS
        ↓
AWS Bedrock — Claude Haiku 4.5
        ↓
Operations dashboard (live inventory + shifts)
```

## Quick Start

```bash
git clone https://github.com/Shriniwas410/pantrypilot.git
cd pantrypilot
pip install -r requirements.txt

# Run in demo mode — no SMS or AWS required
cp .env.example .env
DEMO_MODE=1 python -m src.main
# Dashboard → http://localhost:8011
```

## Demo Walkthrough

1. **Overview** — Dashboard loads live stats: volunteers, shifts, low-stock items, open slots
2. **Inventory** — Table view shows all items with progress bars and status badges
3. **Volunteer SMS** — Demo → click "I can help Saturday morning" → agent books slot, replies via SMS
4. **Staff SMS** — Demo → click "Received 300lbs canned goods from Trader Joe's" → inventory updated
5. **Low Stock** — Demo → "We're almost out of dairy" → agent flags critical item
6. **SMS Log** — See all simulated agent replies

## Project Structure

```
pantrypilot/
├── src/
│   ├── agents/
│   │   ├── volunteer_agent.py  # Shift booking, cancellation, roster queries
│   │   ├── inventory_agent.py  # Stock logging, threshold alerts, queries
│   │   └── report_agent.py     # Weekly summaries and low-stock reports
│   ├── tools/
│   │   ├── storage_tool.py     # Inventory, shifts, volunteers @tools
│   │   └── sms_tool.py         # Twilio send/receive @tools
│   ├── config.py               # All env-driven configuration
│   ├── models.py               # Pydantic data models
│   ├── scheduler.py            # Daily inventory check, shift reminders
│   └── main.py                 # Entry point
├── dashboard/
│   ├── app.py                  # FastAPI routes + Twilio webhook
│   └── templates/index.html    # Operations dashboard UI
├── tests/
│   └── demo_scenario.py        # End-to-end demo scripts
├── .env.example                # Safe template — copy to .env and fill in
└── requirements.txt
```

## Configuration

```bash
cp .env.example .env
```

| Variable | Default | Notes |
|---|---|---|
| `DEMO_MODE` | `1` | `1` = simulated SMS; no Twilio calls made |
| `STORAGE_BACKEND` | `local` | `local` = SQLite; `dynamodb` = production |
| `BEDROCK_MODEL_ID` | `us.anthropic.claude-haiku-4-5-20251001-v1:0` | Haiku 4.5 |
| `PANTRY_NAME` | `St. Mary's Food Pantry` | Displayed in dashboard |
| `PANTRY_STAFF_PHONES` | — | Comma-separated staff phone numbers |
| `TWILIO_FROM_NUMBER` | — | Number volunteers text to |

## Inventory Thresholds

| Level | Condition | Dashboard |
|---|---|---|
| `critical` | < 25% of target | Red blinking bar, alert badge |
| `low` | 25–50% of target | Amber bar |
| `ok` | 50–120% of target | Green bar |
| `abundant` | > 120% of target | Blue bar |

## Agentic AI Design

- **Sender-aware routing** — agent distinguishes volunteer vs. staff SMS and routes accordingly
- **Ambiguity handling** — "Cancel Saturday" resolved by sender role + context, not keyword matching
- **Tool-based architecture** — agents call typed `@tool` functions for every database operation
- **Graceful degradation** — `DEMO_MODE=1` works with zero cloud credentials
- **Automated alerts** — daily inventory check triggers outreach when critical items detected

## Tech Stack

- [AWS Strands Agents SDK](https://github.com/strands-agents/sdk-python)
- [AWS Bedrock](https://aws.amazon.com/bedrock/) — Claude Haiku 4.5
- [FastAPI](https://fastapi.tiangolo.com/) + Jinja2
- [APScheduler](https://apscheduler.readthedocs.io/) — daily inventory monitoring
- [Twilio](https://www.twilio.com/) — SMS
- SQLite (local) / DynamoDB (production)

## License

MIT — see [LICENSE](LICENSE)
