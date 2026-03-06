# CRM MVP Design

**Date:** 2026-03-06
**Status:** Approved

## Overview

A personal CRM for a small sales team (2-5 people) that uses Telegram as its primary interface via openclaw. Every interaction is interpreted by Claude AI and persisted in PostgreSQL. The system manages the full sales pipeline, sends daily briefings, alerts on stagnant deals, and integrates with Gmail and Google Calendar bidirectionally.

The MVP runs locally via Docker Compose. Future versions target VPS or Google Cloud.

---

## Sales Pipeline

7 stages:

```
lead -> discovery -> validation -> scoping -> proposal -> legal/privacy -> closed_win / closed_lost
```

---

## Architecture

```
Docker Compose (local)

  Telegram (openclaw)
        |
        v
  FastAPI App
    - Webhook handler (openclaw)
    - Command router
    - Alert scheduler (APScheduler)
    - Google API client
        |
        +---> Claude API (claude-sonnet-4-6)
        |
        +---> PostgreSQL
        |
        +---> Gmail API (read/send)
        +---> Google Calendar API (read/write)
```

**Key components:**
- **FastAPI** — handles openclaw webhooks, exposes internal API
- **Claude API** — interprets messages, composes briefings, drafts emails, coaches deals
- **PostgreSQL** — single source of truth for all CRM data
- **APScheduler** — background scheduler for daily briefings and proactive alerts
- **Google APIs** — Gmail + Calendar per user via OAuth
- **Docker Compose** — postgres + app, one command to start

---

## Data Model

```sql
users
  id, name, telegram_id, role (admin|member)
  gmail_token, calendar_token, created_at

products
  id, name, description, price

contacts
  id, name, email, phone, company, role
  linkedin_url, social_media (JSONB)
  telegram_user_id, created_at

deals
  id, contact_id, stage, value, owner_id (-> users)
  product_id (-> products)
  product_description  -- per-deal customization
  observations         -- free-text, AI-appendable
  created_at, updated_at

activities
  id, deal_id, type (email|meeting|note|call), content
  created_at, created_by (-> users)

tasks
  id, deal_id, assigned_to (-> users)
  description, due_date, done, created_at
```

**Notes:**
- `social_media` is JSONB — any platform can be stored without schema changes
- `observations` on deals is a living field — Claude appends insights automatically
- `product_description` allows per-deal customization without losing base product info

---

## Telegram Interaction Flows

### A) Free-form natural language
Every message is sent to Claude with full context (deal snapshot + last 10 activities). Claude decides the intent and acts: log note, create task, update stage, answer a question.

Example:
```
User: "Add a note on Joao's deal — he loved the proposal but needs CFO approval"
Bot:  "Note logged on Joao / Acme Corp. Task created: Follow up re CFO approval (due: tomorrow)"
```

### B) Quick commands
```
/pipeline          — all deals grouped by stage
/deal [name]       — full deal details + recent activities
/task [text] @user — create task assigned to team member
/briefing          — on-demand briefing (same as 9am)
/import            — start CSV import flow
/connect-google    — OAuth flow for Gmail + Calendar
```

### C) 9am Daily Briefing (automated, per user)
```
Good morning! Here's your day:

CALENDAR — 2 meetings today
  - 10h: Discovery call with Maria (Acme Corp)
  - 15h: Internal sync

PIPELINE ALERTS
  - "Acme Corp" in Scoping for 14 days — consider moving forward
  - "Beta Ltd" proposal sent 7 days ago — no response

TASKS DUE TODAY
  - Follow up with Joao re: CFO approval (you)
  - Send contract draft — assigned to: Maria

UNREAD EMAILS — 3 from tracked contacts
  - Joao Silva replied to your proposal
```

### D) AI proactive suggestions
APScheduler runs deal-health checks. Claude flags stagnation per stage (configurable thresholds). Alerts go to deal owner via Telegram.

### E) Meeting prep (automatic)
30 minutes before a calendar event with a tracked contact, Claude sends a brief: deal stage, last interaction, open tasks, key observations.

---

## Claude AI Roles

| Role | Trigger | Output |
|---|---|---|
| Message interpreter | Every Telegram message | Action (note/task/stage update/answer) |
| Briefing composer | 9am scheduler | Personalized daily summary |
| Deal coach | Scheduler + stage thresholds | Stagnation alerts |
| Email drafter | User request | Draft shown for approval before send |
| Meeting preparer | 30min before tracked event | Context brief in Telegram |

**Model:** `claude-sonnet-4-6` default. Escalate to `claude-opus-4-6` for complex drafting.

**Context strategy:** Each call receives user message + relevant deal/contact snapshot + last 10 activities. Keeps calls focused and cost-efficient.

---

## Gmail & Calendar Integration

**Gmail:**
- Read emails from tracked contact emails, surface in briefing and `/deal`
- Auto-log incoming/outgoing emails as activities on the matching deal
- Send flow: Claude drafts → preview in Telegram → user approves (yes/edit) → send

**Calendar:**
- Read today's and upcoming events, match attendees to contacts
- Create events via natural language ("Schedule discovery call with Maria next Tuesday 10am")
- New events logged as activities on the deal

**Auth:**
- Each user runs `/connect-google` → receives OAuth URL in Telegram → authorizes → tokens stored per user
- Scopes: `gmail.modify`, `calendar.events`
- Credentials stored in `.env` for local MVP

---

## Team & Multi-user

- Each team member has their own Telegram + Google account
- Deals have one owner but any team member can view and interact
- Tasks assignable to any member
- 9am briefing is personalized per user (their tasks, their calendar, their pipeline)
- Proactive alerts go to deal owner by default
- First user to `/start` becomes admin

**Roles:**
- `admin` — manage users, import data, configure stage thresholds
- `member` — full CRM access, cannot manage users

---

## Import

- CSV import for existing contacts and deals
- Triggered via `/import` command in Telegram
- Admin only

---

## Local Setup

```
docker compose up
```

Services:
- `app` — FastAPI + APScheduler
- `db` — PostgreSQL

Environment variables via `.env`:
- `ANTHROPIC_API_KEY`
- `OPENCLAW_WEBHOOK_SECRET`
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`
- `DATABASE_URL`

---

## Future (post-MVP)

- Deploy to VPS or Google Cloud Run
- Web dashboard (read-only pipeline view)
- WhatsApp interface
- Reporting and deal analytics
