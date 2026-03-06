# CRM AI Automation

A Telegram-based CRM for small sales teams, powered by Claude AI. Every interaction is interpreted by AI and persisted in PostgreSQL. Supports Gmail and Google Calendar integration, daily briefings, deal pipeline management, and automated alerts.

## Features

- **Telegram interface** via [openclaw](https://docs.openclaw.ai/) — natural language + slash commands
- **Claude AI** interprets messages, drafts emails, composes briefings, coaches deals
- **Sales pipeline** with 7 stages: Lead → Discovery → Validation → Scoping → Proposal → Legal → Closed
- **Daily 9am briefing** — tasks, calendar events, stagnant deals, unread emails
- **Deal health alerts** — flags deals that haven't moved past their stage threshold
- **Meeting prep** — 30-min auto-brief before any meeting with a tracked contact
- **Gmail integration** — read unread emails from contacts, draft and send emails with approval flow
- **Google Calendar integration** — read events, create meetings
- **CSV import** for existing contacts and deals
- **Multi-user** support (2-5 team members), personalized per-user briefings

## Pipeline Stages

```
lead → discovery → validation → scoping → proposal → legal → closed_win / closed_lost
```

## Requirements

- Python 3.12+
- Docker + Docker Compose
- Anthropic API key
- openclaw account and webhook secret
- Google Cloud project with Gmail and Calendar APIs enabled

## Quick Start

```bash
# 1. Clone the repo
git clone git@github.com:cacaprog/crm-ai-mvp.git
cd crm-ai-mvp

# 2. Configure environment
cp .env.example .env
# Edit .env with your keys (see Configuration below)

# 3. Start services
docker compose up

# 4. Run database migrations
uv run alembic upgrade head
```

The app will be running at `http://localhost:8000`.

## Configuration

Copy `.env.example` to `.env` and fill in:

```env
DATABASE_URL=postgresql+asyncpg://crm:crm@db:5432/crm
ANTHROPIC_API_KEY=sk-ant-...
OPENCLAW_WEBHOOK_SECRET=your-openclaw-secret
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
APP_BASE_URL=http://localhost:8000
```

### Google API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable Gmail API and Google Calendar API
3. Create OAuth 2.0 credentials (Web application)
4. Add `http://localhost:8000/auth/google/callback` as an authorized redirect URI
5. Copy Client ID and Client Secret to `.env`

### openclaw Setup

1. Create a bot at [openclaw.ai](https://docs.openclaw.ai/)
2. Set the webhook URL to `https://your-domain/telegram/webhook`
3. Copy the webhook secret to `.env`

> For local development, use [ngrok](https://ngrok.com/) to expose your local server:
> ```bash
> ngrok http 8000
> # Then set the ngrok URL as your openclaw webhook
> ```

## Telegram Commands

| Command | Description |
|---|---|
| `/start` | Register with the CRM (first user becomes admin) |
| `/pipeline` | View all open deals grouped by stage |
| `/deal [name]` | View full deal details, activities, and tasks |
| `/task [description]` | Create a task assigned to yourself |
| `/briefing` | Trigger your daily briefing on demand |
| `/connect-google` | Link your Gmail and Google Calendar |
| `/import` | Import contacts or deals from CSV (admin only) |

### Natural Language Examples

Beyond commands, just talk to the bot:

```
"Add a note on Acme deal — João loved the proposal but needs CFO approval"
"Create a task to follow up with Maria next Tuesday"
"Move the Beta Ltd deal to proposal stage"
"Draft a follow-up email to João"
"Add a new contact: Alice Smith, CTO at TechCorp, alice@techcorp.com"
```

## CSV Import Format

### Contacts CSV

```csv
name,email,company,role,phone,linkedin_url
Alice Smith,alice@acme.com,Acme Corp,CTO,+55 11 99999-9999,https://linkedin.com/in/alice
```

Required: `name`. All other fields optional.

### Deals CSV

```csv
contact_email,stage,value,observations,product_description
alice@acme.com,proposal,50000,Interested in annual plan,Enterprise license
```

Required: `contact_email`, `stage`. Contact must already exist in the system.

Valid stages: `lead`, `discovery`, `validation`, `scoping`, `proposal`, `legal`, `closed_win`, `closed_lost`

## Project Structure

```
src/
  ai/                   # Claude AI — interpreter, briefing composer, email drafter
  google/               # Gmail and Calendar integrations, OAuth
  routers/              # FastAPI routers (Google OAuth callback)
  scheduler/            # APScheduler jobs — briefing, alerts, meeting prep
  services/             # Business logic — contacts, deals, tasks, users, import
  telegram/             # Webhook router, command and message handlers, sender
  config.py             # Settings loaded from .env
  database.py           # SQLAlchemy async engine and session
  main.py               # FastAPI app with lifespan scheduler
  models.py             # SQLAlchemy models

tests/                  # pytest test suite (36 tests)
alembic/                # Database migrations
docs/plans/             # Design doc and implementation plan
```

## Development

### Running Tests

```bash
uv run pytest tests/ -v
```

### Running Migrations

```bash
# Apply all migrations
uv run alembic upgrade head

# Generate a new migration after model changes
uv run alembic revision --autogenerate -m "description"

# Check migration status
uv run alembic current
```

### Local Development (without Docker)

```bash
# Install dependencies
pip install uv
uv sync --extra dev

# Start only the database
docker compose up db -d

# Run the app with hot reload
uv run uvicorn src.main:app --reload
```

## Architecture

```
Telegram (openclaw)
      |
      v
FastAPI App  ──────>  Claude API (claude-sonnet-4-6)
      |
      +──> PostgreSQL (contacts, deals, activities, tasks)
      |
      +──> Gmail API    (read emails, send drafts)
      +──> Calendar API (read events, create meetings)
      |
APScheduler
  - 9:00am  daily briefing (per user)
  - 9:30am  deal health alerts (stagnation check)
  - every 30min  meeting prep (upcoming events)
```

## Stagnation Thresholds

Deals that haven't been updated past these thresholds trigger alerts:

| Stage | Days |
|---|---|
| Lead | 7 |
| Discovery | 7 |
| Validation | 10 |
| Scoping | 14 |
| Proposal | 7 |
| Legal | 10 |

## Roadmap

- Web dashboard (read-only pipeline view)
- VPS / Google Cloud Run deployment
- WhatsApp interface
- Deal analytics and reporting
- Multi-language support
