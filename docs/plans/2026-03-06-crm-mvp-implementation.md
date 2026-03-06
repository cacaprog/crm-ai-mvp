# CRM MVP Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Telegram-based CRM MVP with Claude AI, PostgreSQL, Gmail, and Google Calendar integration for a small sales team.

**Architecture:** FastAPI app receives Telegram webhooks via openclaw, passes messages to Claude for interpretation, persists all data in PostgreSQL via SQLAlchemy async, and runs scheduled jobs (APScheduler) for daily briefings and deal health alerts.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.x (async), Alembic, asyncpg, APScheduler, anthropic SDK, google-api-python-client, pytest, pytest-asyncio, Docker Compose

---

## Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `docker-compose.yml`
- Create: `.env.example`
- Create: `src/__init__.py`
- Create: `src/main.py`
- Create: `tests/__init__.py`

**Step 1: Create directory structure**

```bash
mkdir -p src tests docs/plans
```

**Step 2: Create `pyproject.toml`**

```toml
[project]
name = "crm-ai-automation"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy[asyncio]>=2.0.0",
    "asyncpg>=0.29.0",
    "alembic>=1.13.0",
    "anthropic>=0.40.0",
    "apscheduler>=3.10.0",
    "google-api-python-client>=2.150.0",
    "google-auth-oauthlib>=1.2.0",
    "google-auth-httplib2>=0.2.0",
    "httpx>=0.27.0",
    "python-dotenv>=1.0.0",
    "pydantic-settings>=2.5.0",
    "pydantic>=2.9.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.24.0",
    "pytest-mock>=3.14.0",
    "httpx>=0.27.0",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

**Step 3: Create `docker-compose.yml`**

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: crm
      POSTGRES_PASSWORD: crm
      POSTGRES_DB: crm
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  app:
    build: .
    ports:
      - "8000:8000"
    env_file: .env
    depends_on:
      - db
    volumes:
      - .:/app
    command: uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  pgdata:
```

**Step 4: Create `Dockerfile`**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install -e .
COPY . .
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 5: Create `.env.example`**

```
DATABASE_URL=postgresql+asyncpg://crm:crm@db:5432/crm
ANTHROPIC_API_KEY=sk-ant-...
OPENCLAW_WEBHOOK_SECRET=your-secret
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
APP_BASE_URL=http://localhost:8000
```

**Step 6: Create `src/config.py`**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    anthropic_api_key: str
    openclaw_webhook_secret: str
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str
    app_base_url: str

    class Config:
        env_file = ".env"

settings = Settings()
```

**Step 7: Create minimal `src/main.py`**

```python
from fastapi import FastAPI
from src.config import settings

app = FastAPI(title="CRM AI Automation")

@app.get("/health")
async def health():
    return {"status": "ok"}
```

**Step 8: Write and run health test**

`tests/test_health.py`:
```python
import pytest
from httpx import AsyncClient, ASGITransport
from src.main import app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

Run: `pytest tests/test_health.py -v`
Expected: PASS

**Step 9: Commit**

```bash
git init
git add .
git commit -m "feat: project scaffold — FastAPI, Docker Compose, config"
```

---

## Task 2: Database Models

**Files:**
- Create: `src/database.py`
- Create: `src/models.py`
- Create: `alembic.ini`
- Create: `alembic/env.py`

**Step 1: Create `src/database.py`**

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from src.config import settings

engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
```

**Step 2: Create `src/models.py`**

```python
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    String, Integer, Float, Boolean, Text, DateTime, Enum,
    ForeignKey, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base

class UserRole(str, enum.Enum):
    admin = "admin"
    member = "member"

class DealStage(str, enum.Enum):
    lead = "lead"
    discovery = "discovery"
    validation = "validation"
    scoping = "scoping"
    proposal = "proposal"
    legal = "legal"
    closed_win = "closed_win"
    closed_lost = "closed_lost"

class ActivityType(str, enum.Enum):
    email = "email"
    meeting = "meeting"
    note = "note"
    call = "call"

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    telegram_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.member)
    gmail_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    calendar_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

class Contact(Base):
    __tablename__ = "contacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    social_media: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    telegram_user_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deals: Mapped[list["Deal"]] = relationship("Deal", back_populates="contact")

class Deal(Base):
    __tablename__ = "deals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("contacts.id"))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id"), nullable=True)
    stage: Mapped[DealStage] = mapped_column(Enum(DealStage), default=DealStage.lead)
    value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    product_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    contact: Mapped["Contact"] = relationship("Contact", back_populates="deals")
    owner: Mapped["User"] = relationship("User")
    product: Mapped[Optional["Product"]] = relationship("Product")
    activities: Mapped[list["Activity"]] = relationship("Activity", back_populates="deal")
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="deal")

class Activity(Base):
    __tablename__ = "activities"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    type: Mapped[ActivityType] = mapped_column(Enum(ActivityType))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deal: Mapped["Deal"] = relationship("Deal", back_populates="activities")

class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    deal_id: Mapped[Optional[int]] = mapped_column(ForeignKey("deals.id"), nullable=True)
    assigned_to: Mapped[int] = mapped_column(ForeignKey("users.id"))
    description: Mapped[str] = mapped_column(Text)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    deal: Mapped[Optional["Deal"]] = relationship("Deal", back_populates="tasks")
    assignee: Mapped["User"] = relationship("User")
```

**Step 3: Initialize Alembic**

```bash
pip install -e ".[dev]"
alembic init alembic
```

**Step 4: Configure `alembic/env.py`** (replace target_metadata section)

```python
# At top of alembic/env.py, after imports:
import sys
sys.path.insert(0, ".")
from src.database import Base
from src.models import *  # noqa — ensures models are registered
from src.config import settings

# Replace the target_metadata line:
target_metadata = Base.metadata

# Replace the run_migrations_online function with async version:
from sqlalchemy.ext.asyncio import async_engine_from_config
import asyncio

def run_migrations_online():
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async def do_run_migrations(connection):
        await connection.run_sync(do_run_migrations_sync)

    def do_run_migrations_sync(connection):
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    async def run_async_migrations():
        async with connectable.connect() as connection:
            await do_run_migrations(connection)
        await connectable.dispose()

    asyncio.run(run_async_migrations())
```

**Step 5: Set sqlalchemy.url in `alembic.ini`**

```ini
sqlalchemy.url = postgresql+asyncpg://crm:crm@localhost:5432/crm
```

**Step 6: Generate and run initial migration**

```bash
docker compose up db -d
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

Expected: All tables created successfully.

**Step 7: Commit**

```bash
git add .
git commit -m "feat: database models and initial migration"
```

---

## Task 3: User Registration — /start Command

**Files:**
- Create: `src/telegram/router.py`
- Create: `src/telegram/handlers/start.py`
- Create: `src/services/user_service.py`
- Create: `tests/test_user_service.py`
- Modify: `src/main.py`

**Step 1: Create `src/services/user_service.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models import User, UserRole

async def get_or_create_user(db: AsyncSession, telegram_id: str, name: str) -> tuple[User, bool]:
    """Returns (user, is_new). First user becomes admin."""
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user:
        return user, False

    count_result = await db.execute(select(User))
    existing = count_result.scalars().all()
    role = UserRole.admin if len(existing) == 0 else UserRole.member

    user = User(telegram_id=telegram_id, name=name, role=role)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user, True

async def get_user_by_telegram_id(db: AsyncSession, telegram_id: str) -> User | None:
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()
```

**Step 2: Write tests for user service**

`tests/test_user_service.py`:
```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.services.user_service import get_or_create_user
from src.models import UserRole

@pytest.mark.asyncio
async def test_first_user_becomes_admin():
    db = AsyncMock()
    # No existing users
    db.execute.side_effect = [
        MagicMock(scalar_one_or_none=lambda: None),  # user lookup
        MagicMock(scalars=lambda: MagicMock(all=lambda: [])),  # count
    ]
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    user, is_new = await get_or_create_user(db, "123", "Alice")
    assert is_new is True
    assert user.role == UserRole.admin

@pytest.mark.asyncio
async def test_second_user_becomes_member():
    db = AsyncMock()
    existing_user = MagicMock()
    db.execute.side_effect = [
        MagicMock(scalar_one_or_none=lambda: None),
        MagicMock(scalars=lambda: MagicMock(all=lambda: [existing_user])),
    ]
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    user, is_new = await get_or_create_user(db, "456", "Bob")
    assert user.role == UserRole.member
```

Run: `pytest tests/test_user_service.py -v`
Expected: PASS

**Step 3: Create openclaw webhook handler structure**

`src/telegram/router.py`:
```python
from fastapi import APIRouter, Request, Header, HTTPException
from src.config import settings
from src.database import AsyncSessionLocal
from src.telegram.handlers.start import handle_start
from src.telegram.handlers.commands import handle_command
from src.telegram.handlers.message import handle_message
import hmac, hashlib

router = APIRouter(prefix="/telegram", tags=["telegram"])

def verify_signature(body: bytes, signature: str) -> bool:
    expected = hmac.new(
        settings.openclaw_webhook_secret.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)

@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_openclaw_signature: str = Header(None)
):
    body = await request.body()
    if x_openclaw_signature and not verify_signature(body, x_openclaw_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    message = payload.get("message", {})
    text = message.get("text", "")
    telegram_id = str(message.get("from", {}).get("id", ""))
    name = message.get("from", {}).get("first_name", "User")
    chat_id = str(message.get("chat", {}).get("id", telegram_id))

    async with AsyncSessionLocal() as db:
        if text == "/start":
            return await handle_start(db, telegram_id, name, chat_id)
        elif text.startswith("/"):
            return await handle_command(db, telegram_id, chat_id, text)
        else:
            return await handle_message(db, telegram_id, chat_id, text)
```

**Step 4: Create `src/telegram/handlers/start.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.user_service import get_or_create_user
from src.telegram.sender import send_message

async def handle_start(db: AsyncSession, telegram_id: str, name: str, chat_id: str):
    user, is_new = await get_or_create_user(db, telegram_id, name)
    if is_new:
        role_msg = "You are the admin." if user.role.value == "admin" else "You joined as a member."
        await send_message(chat_id, f"Welcome to your CRM, {name}! {role_msg}\n\nUse /connect-google to link Gmail & Calendar.")
    else:
        await send_message(chat_id, f"Welcome back, {name}!")
    return {"ok": True}
```

**Step 5: Create `src/telegram/sender.py`**

```python
import httpx
from src.config import settings

OPENCLAW_API_URL = "https://api.openclaw.ai/v1/messages"

async def send_message(chat_id: str, text: str) -> None:
    async with httpx.AsyncClient() as client:
        await client.post(
            OPENCLAW_API_URL,
            headers={"Authorization": f"Bearer {settings.openclaw_webhook_secret}"},
            json={"chat_id": chat_id, "text": text},
        )
```

**Step 6: Register router in `src/main.py`**

```python
from fastapi import FastAPI
from src.config import settings
from src.telegram.router import router as telegram_router

app = FastAPI(title="CRM AI Automation")
app.include_router(telegram_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
```

**Step 7: Commit**

```bash
git add .
git commit -m "feat: telegram webhook handler, /start command, user registration"
```

---

## Task 4: Core CRM Services (Contacts, Deals, Tasks)

**Files:**
- Create: `src/services/contact_service.py`
- Create: `src/services/deal_service.py`
- Create: `src/services/task_service.py`
- Create: `tests/test_deal_service.py`

**Step 1: Create `src/services/contact_service.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from src.models import Contact

async def find_contact_by_name_or_email(db: AsyncSession, query: str) -> Contact | None:
    result = await db.execute(
        select(Contact).where(
            or_(
                Contact.name.ilike(f"%{query}%"),
                Contact.email.ilike(f"%{query}%")
            )
        ).limit(1)
    )
    return result.scalar_one_or_none()

async def create_contact(db: AsyncSession, **kwargs) -> Contact:
    contact = Contact(**kwargs)
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact

async def list_contacts(db: AsyncSession) -> list[Contact]:
    result = await db.execute(select(Contact).order_by(Contact.name))
    return list(result.scalars().all())
```

**Step 2: Create `src/services/deal_service.py`**

```python
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from src.models import Deal, DealStage, Activity, ActivityType

# Days before a deal is considered stagnant per stage
STAGNATION_THRESHOLDS = {
    DealStage.lead: 7,
    DealStage.discovery: 7,
    DealStage.validation: 10,
    DealStage.scoping: 14,
    DealStage.proposal: 7,
    DealStage.legal: 10,
}

async def get_deal_with_context(db: AsyncSession, deal_id: int) -> Deal | None:
    result = await db.execute(
        select(Deal)
        .options(
            selectinload(Deal.contact),
            selectinload(Deal.owner),
            selectinload(Deal.activities),
            selectinload(Deal.tasks),
        )
        .where(Deal.id == deal_id)
    )
    return result.scalar_one_or_none()

async def list_open_deals(db: AsyncSession) -> list[Deal]:
    result = await db.execute(
        select(Deal)
        .options(selectinload(Deal.contact), selectinload(Deal.owner))
        .where(Deal.stage.notin_([DealStage.closed_win, DealStage.closed_lost]))
        .order_by(Deal.updated_at)
    )
    return list(result.scalars().all())

async def update_deal_stage(db: AsyncSession, deal: Deal, new_stage: DealStage) -> Deal:
    deal.stage = new_stage
    deal.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(deal)
    return deal

async def log_activity(
    db: AsyncSession, deal_id: int, activity_type: ActivityType,
    content: str, created_by: int | None = None
) -> Activity:
    activity = Activity(
        deal_id=deal_id,
        type=activity_type,
        content=content,
        created_by=created_by
    )
    db.add(activity)
    await db.commit()
    return activity

async def get_stagnant_deals(db: AsyncSession) -> list[tuple[Deal, int]]:
    """Returns (deal, days_stagnant) for deals past their stage threshold."""
    deals = await list_open_deals(db)
    stagnant = []
    now = datetime.utcnow()
    for deal in deals:
        threshold = STAGNATION_THRESHOLDS.get(deal.stage)
        if threshold:
            days = (now - deal.updated_at).days
            if days >= threshold:
                stagnant.append((deal, days))
    return stagnant
```

**Step 3: Create `src/services/task_service.py`**

```python
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from src.models import Task

async def create_task(
    db: AsyncSession, description: str, assigned_to: int,
    deal_id: int | None = None, due_date: datetime | None = None
) -> Task:
    task = Task(
        description=description,
        assigned_to=assigned_to,
        deal_id=deal_id,
        due_date=due_date
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task

async def get_tasks_for_user(db: AsyncSession, user_id: int, due_today: bool = False) -> list[Task]:
    query = select(Task).options(selectinload(Task.deal)).where(
        Task.assigned_to == user_id,
        Task.done == False
    )
    if due_today:
        today = datetime.utcnow().date()
        query = query.where(Task.due_date >= today, Task.due_date < today + timedelta(days=1))
    result = await db.execute(query)
    return list(result.scalars().all())

async def complete_task(db: AsyncSession, task_id: int) -> Task | None:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task:
        task.done = True
        await db.commit()
    return task
```

**Step 4: Write deal service tests**

`tests/test_deal_service.py`:
```python
import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock
from src.services.deal_service import get_stagnant_deals, STAGNATION_THRESHOLDS
from src.models import Deal, DealStage

def make_deal(stage: DealStage, days_old: int) -> Deal:
    deal = MagicMock(spec=Deal)
    deal.stage = stage
    deal.updated_at = datetime.utcnow() - timedelta(days=days_old)
    return deal

@pytest.mark.asyncio
async def test_stagnant_deal_detected(monkeypatch):
    stale_deal = make_deal(DealStage.proposal, days=8)
    fresh_deal = make_deal(DealStage.proposal, days=3)

    from src.services import deal_service
    monkeypatch.setattr(deal_service, "list_open_deals", lambda db: [stale_deal, fresh_deal])

    from sqlalchemy.ext.asyncio import AsyncSession
    db = MagicMock(spec=AsyncSession)
    results = await get_stagnant_deals(db)

    assert len(results) == 1
    assert results[0][0] == stale_deal
```

Run: `pytest tests/test_deal_service.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add .
git commit -m "feat: contact, deal, task services with stagnation detection"
```

---

## Task 5: Claude Message Interpreter

**Files:**
- Create: `src/ai/interpreter.py`
- Create: `src/ai/prompts.py`
- Create: `src/telegram/handlers/message.py`
- Create: `tests/test_interpreter.py`

**Step 1: Create `src/ai/prompts.py`**

```python
SYSTEM_PROMPT = """You are an AI assistant embedded in a CRM system for a sales team.
Your job is to interpret the user's message and return a structured JSON action.

Pipeline stages: lead -> discovery -> validation -> scoping -> proposal -> legal -> closed_win / closed_lost

Always respond with valid JSON in this format:
{
  "action": "log_note" | "create_task" | "update_stage" | "create_contact" | "create_deal" | "answer" | "unknown",
  "data": { ... action-specific fields ... },
  "reply": "Human-readable confirmation message to send back to the user"
}

Action data schemas:
- log_note: { "deal_query": str, "content": str }
- create_task: { "description": str, "deal_query": str | null, "assign_to_name": str | null, "due_date": str | null }
- update_stage: { "deal_query": str, "new_stage": str }
- create_contact: { "name": str, "email": str | null, "company": str | null, "role": str | null }
- create_deal: { "contact_query": str, "stage": str }
- answer: { "text": str }
- unknown: {}
"""

def build_user_context(deals: list, recent_tasks: list) -> str:
    deal_summaries = []
    for d in deals[:10]:
        deal_summaries.append(f"- Deal: {d.contact.name} / {d.contact.company} | Stage: {d.stage.value} | Owner: {d.owner.name}")
    task_summaries = [f"- Task: {t.description} (due: {t.due_date})" for t in recent_tasks[:5]]
    return "\n".join(["CURRENT PIPELINE:"] + deal_summaries + ["\nOPEN TASKS:"] + task_summaries)
```

**Step 2: Create `src/ai/interpreter.py`**

```python
import json
from anthropic import AsyncAnthropic
from src.config import settings
from src.ai.prompts import SYSTEM_PROMPT, build_user_context

client = AsyncAnthropic(api_key=settings.anthropic_api_key)

async def interpret_message(user_message: str, context: str) -> dict:
    """Send message + CRM context to Claude, get structured action back."""
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"{context}\n\nUser message: {user_message}"}
        ]
    )
    text = response.content[0].text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"action": "unknown", "data": {}, "reply": "Sorry, I didn't understand that."}
```

**Step 3: Create `src/telegram/handlers/message.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.user_service import get_user_by_telegram_id
from src.services.deal_service import list_open_deals, log_activity, find_deal_by_contact_query
from src.services.contact_service import find_contact_by_name_or_email
from src.services.task_service import create_task, get_tasks_for_user
from src.ai.interpreter import interpret_message
from src.ai.prompts import build_user_context
from src.telegram.sender import send_message
from src.models import ActivityType
from datetime import datetime

async def handle_message(db: AsyncSession, telegram_id: str, chat_id: str, text: str):
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        await send_message(chat_id, "Please run /start first.")
        return {"ok": True}

    deals = await list_open_deals(db)
    tasks = await get_tasks_for_user(db, user.id)
    context = build_user_context(deals, tasks)

    result = await interpret_message(text, context)
    action = result.get("action", "unknown")
    data = result.get("data", {})
    reply = result.get("reply", "Done.")

    if action == "log_note":
        deal = await find_deal_by_contact_query(db, data.get("deal_query", ""))
        if deal:
            await log_activity(db, deal.id, ActivityType.note, data["content"], user.id)

    elif action == "create_task":
        deal = None
        if data.get("deal_query"):
            deal = await find_deal_by_contact_query(db, data["deal_query"])
        due = None
        if data.get("due_date"):
            try:
                due = datetime.fromisoformat(data["due_date"])
            except ValueError:
                pass
        await create_task(db, data["description"], user.id, deal.id if deal else None, due)

    elif action == "update_stage":
        from src.models import DealStage
        deal = await find_deal_by_contact_query(db, data.get("deal_query", ""))
        if deal:
            new_stage = DealStage(data["new_stage"])
            from src.services.deal_service import update_deal_stage
            await update_deal_stage(db, deal, new_stage)

    await send_message(chat_id, reply)
    return {"ok": True}
```

**Step 4: Add `find_deal_by_contact_query` to deal_service.py**

```python
async def find_deal_by_contact_query(db: AsyncSession, query: str) -> Deal | None:
    result = await db.execute(
        select(Deal)
        .join(Deal.contact)
        .options(selectinload(Deal.contact), selectinload(Deal.owner))
        .where(
            or_(Contact.name.ilike(f"%{query}%"), Contact.company.ilike(f"%{query}%"))
        )
        .where(Deal.stage.notin_([DealStage.closed_win, DealStage.closed_lost]))
        .limit(1)
    )
    return result.scalar_one_or_none()
```

**Step 5: Write interpreter test**

`tests/test_interpreter.py`:
```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

@pytest.mark.asyncio
async def test_interpret_returns_log_note():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"action":"log_note","data":{"deal_query":"Acme","content":"Liked proposal"},"reply":"Note logged."}')]

    with patch("src.ai.interpreter.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        from src.ai.interpreter import interpret_message
        result = await interpret_message("Add note on Acme — liked proposal", "context")

    assert result["action"] == "log_note"
    assert result["data"]["deal_query"] == "Acme"

@pytest.mark.asyncio
async def test_interpret_handles_bad_json():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="not json")]

    with patch("src.ai.interpreter.client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        from src.ai.interpreter import interpret_message
        result = await interpret_message("anything", "context")

    assert result["action"] == "unknown"
```

Run: `pytest tests/test_interpreter.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add .
git commit -m "feat: Claude message interpreter with structured action routing"
```

---

## Task 6: Telegram Commands

**Files:**
- Create: `src/telegram/handlers/commands.py`
- Create: `tests/test_commands.py`

**Step 1: Create `src/telegram/handlers/commands.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.deal_service import list_open_deals, find_deal_by_contact_query
from src.services.user_service import get_user_by_telegram_id
from src.services.task_service import get_tasks_for_user
from src.telegram.sender import send_message
from src.models import DealStage

STAGE_ORDER = [s for s in DealStage if s not in (DealStage.closed_win, DealStage.closed_lost)]

async def handle_command(db: AsyncSession, telegram_id: str, chat_id: str, text: str):
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        await send_message(chat_id, "Please run /start first.")
        return {"ok": True}

    parts = text.split(maxsplit=1)
    command = parts[0].lower()
    args = parts[1] if len(parts) > 1 else ""

    if command == "/pipeline":
        await cmd_pipeline(db, chat_id)
    elif command == "/deal":
        await cmd_deal(db, chat_id, args)
    elif command == "/briefing":
        from src.scheduler.briefing import send_briefing_to_user
        await send_briefing_to_user(db, user, chat_id)
    elif command == "/connect-google":
        from src.google.auth import get_auth_url
        url = get_auth_url(user.id)
        await send_message(chat_id, f"Connect your Google account:\n{url}")
    elif command == "/task":
        await cmd_task(db, chat_id, user, args)
    else:
        await send_message(chat_id, "Unknown command. Try /pipeline, /deal [name], /briefing, /connect-google")

    return {"ok": True}

async def cmd_pipeline(db: AsyncSession, chat_id: str):
    deals = await list_open_deals(db)
    if not deals:
        await send_message(chat_id, "No open deals.")
        return
    by_stage = {s: [] for s in STAGE_ORDER}
    for d in deals:
        if d.stage in by_stage:
            by_stage[d.stage].append(d)
    lines = ["--- PIPELINE ---"]
    for stage in STAGE_ORDER:
        stage_deals = by_stage[stage]
        if stage_deals:
            lines.append(f"\n[{stage.value.upper()}]")
            for d in stage_deals:
                val = f" (${d.value:,.0f})" if d.value else ""
                lines.append(f"  - {d.contact.name} / {d.contact.company or ''}{val} @{d.owner.name}")
    await send_message(chat_id, "\n".join(lines))

async def cmd_deal(db: AsyncSession, chat_id: str, query: str):
    if not query:
        await send_message(chat_id, "Usage: /deal [contact or company name]")
        return
    deal = await find_deal_by_contact_query(db, query)
    if not deal:
        await send_message(chat_id, f"No open deal found for '{query}'.")
        return
    lines = [
        f"--- {deal.contact.name} ---",
        f"Company: {deal.contact.company or 'N/A'}",
        f"Stage: {deal.stage.value}",
        f"Value: ${deal.value:,.0f}" if deal.value else "Value: N/A",
        f"Owner: {deal.owner.name}",
    ]
    if deal.observations:
        lines.append(f"Observations: {deal.observations}")
    if deal.activities:
        lines.append("\nRecent activities:")
        for a in sorted(deal.activities, key=lambda x: x.created_at, reverse=True)[:5]:
            lines.append(f"  [{a.type.value}] {a.content[:80]}")
    if deal.tasks:
        open_tasks = [t for t in deal.tasks if not t.done]
        if open_tasks:
            lines.append("\nOpen tasks:")
            for t in open_tasks:
                due = f" (due: {t.due_date.date()})" if t.due_date else ""
                lines.append(f"  - {t.description}{due}")
    await send_message(chat_id, "\n".join(lines))

async def cmd_task(db: AsyncSession, chat_id: str, user, args: str):
    if not args:
        await send_message(chat_id, "Usage: /task [description]")
        return
    from src.services.task_service import create_task
    task = await create_task(db, description=args, assigned_to=user.id)
    await send_message(chat_id, f"Task created: {task.description}")
```

**Step 2: Commit**

```bash
git add .
git commit -m "feat: /pipeline, /deal, /task, /briefing, /connect-google commands"
```

---

## Task 7: Google OAuth Integration

**Files:**
- Create: `src/google/auth.py`
- Create: `src/routers/google_auth.py`
- Modify: `src/main.py`

**Step 1: Create `src/google/auth.py`**

```python
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from src.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar.events",
]

def _make_flow() -> Flow:
    return Flow.from_client_config(
        {
            "web": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.google_redirect_uri],
            }
        },
        scopes=SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )

def get_auth_url(user_id: int) -> str:
    flow = _make_flow()
    url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        state=str(user_id),
        prompt="consent",
    )
    return url

def exchange_code(code: str) -> dict:
    flow = _make_flow()
    flow.fetch_token(code=code)
    creds = flow.credentials
    return json.loads(creds.to_json())

def credentials_from_token(token_json: str) -> Credentials:
    return Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)
```

**Step 2: Create `src/routers/google_auth.py`**

```python
from fastapi import APIRouter, Request
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models import User
from src.google.auth import exchange_code
import json

router = APIRouter(prefix="/auth", tags=["auth"])

@router.get("/google/callback")
async def google_callback(request: Request, code: str, state: str):
    user_id = int(state)
    token = exchange_code(code)
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.gmail_token = json.dumps(token)
            user.calendar_token = json.dumps(token)
            await db.commit()
    return {"message": "Google account connected! You can close this tab and return to Telegram."}
```

**Step 3: Register router in `src/main.py`**

```python
from src.routers.google_auth import router as google_auth_router
app.include_router(google_auth_router)
```

**Step 4: Commit**

```bash
git add .
git commit -m "feat: Google OAuth flow for Gmail and Calendar"
```

---

## Task 8: Gmail Integration

**Files:**
- Create: `src/google/gmail.py`
- Create: `tests/test_gmail.py`

**Step 1: Create `src/google/gmail.py`**

```python
import base64
import email as email_lib
from googleapiclient.discovery import build
from src.google.auth import credentials_from_token

def _gmail_service(token_json: str):
    creds = credentials_from_token(token_json)
    return build("gmail", "v1", credentials=creds)

def get_unread_from_contacts(token_json: str, contact_emails: list[str]) -> list[dict]:
    """Returns unread emails from known contact emails."""
    service = _gmail_service(token_json)
    query = " OR ".join([f"from:{e}" for e in contact_emails]) + " is:unread"
    results = service.users().messages().list(userId="me", q=query, maxResults=10).execute()
    messages = results.get("messages", [])
    emails = []
    for m in messages:
        msg = service.users().messages().get(userId="me", id=m["id"], format="metadata",
              metadataHeaders=["From", "Subject", "Date"]).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        emails.append({
            "id": m["id"],
            "from": headers.get("From", ""),
            "subject": headers.get("Subject", ""),
            "date": headers.get("Date", ""),
        })
    return emails

def send_email(token_json: str, to: str, subject: str, body: str) -> str:
    """Send email and return message ID."""
    service = _gmail_service(token_json)
    message = email_lib.message.EmailMessage()
    message.set_content(body)
    message["To"] = to
    message["Subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    return sent["id"]
```

**Step 2: Write Gmail tests (mocked)**

`tests/test_gmail.py`:
```python
import pytest
from unittest.mock import patch, MagicMock

def test_send_email_returns_message_id():
    with patch("src.google.gmail.build") as mock_build, \
         patch("src.google.gmail.credentials_from_token") as mock_creds:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.users().messages().send().execute.return_value = {"id": "msg-123"}

        from src.google.gmail import send_email
        msg_id = send_email("{}", "to@example.com", "Subject", "Body")
        assert msg_id == "msg-123"
```

Run: `pytest tests/test_gmail.py -v`
Expected: PASS

**Step 3: Commit**

```bash
git add .
git commit -m "feat: Gmail read and send integration"
```

---

## Task 9: Google Calendar Integration

**Files:**
- Create: `src/google/calendar.py`
- Create: `tests/test_calendar.py`

**Step 1: Create `src/google/calendar.py`**

```python
from datetime import datetime, timezone
from googleapiclient.discovery import build
from src.google.auth import credentials_from_token

def _calendar_service(token_json: str):
    creds = credentials_from_token(token_json)
    return build("calendar", "v3", credentials=creds)

def get_todays_events(token_json: str) -> list[dict]:
    service = _calendar_service(token_json)
    now = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0).isoformat()
    end = now.replace(hour=23, minute=59, second=59).isoformat()
    result = service.events().list(
        calendarId="primary",
        timeMin=start,
        timeMax=end,
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    events = []
    for e in result.get("items", []):
        attendees = [a["email"] for a in e.get("attendees", [])]
        events.append({
            "id": e["id"],
            "summary": e.get("summary", "No title"),
            "start": e["start"].get("dateTime", e["start"].get("date")),
            "attendees": attendees,
        })
    return events

def get_upcoming_events(token_json: str, hours_ahead: int = 1) -> list[dict]:
    """Get events starting in the next N hours."""
    from datetime import timedelta
    service = _calendar_service(token_json)
    now = datetime.now(timezone.utc)
    end = now + timedelta(hours=hours_ahead)
    result = service.events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    return [
        {
            "id": e["id"],
            "summary": e.get("summary", "No title"),
            "start": e["start"].get("dateTime"),
            "attendees": [a["email"] for a in e.get("attendees", [])],
        }
        for e in result.get("items", [])
    ]

def create_event(token_json: str, summary: str, start: datetime, end: datetime, attendee_emails: list[str]) -> str:
    service = _calendar_service(token_json)
    event = {
        "summary": summary,
        "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
        "attendees": [{"email": e} for e in attendee_emails],
    }
    created = service.events().insert(calendarId="primary", body=event, sendUpdates="all").execute()
    return created["id"]
```

**Step 2: Write Calendar tests (mocked)**

`tests/test_calendar.py`:
```python
import pytest
from unittest.mock import patch, MagicMock

def test_get_todays_events_returns_list():
    with patch("src.google.calendar.build") as mock_build, \
         patch("src.google.calendar.credentials_from_token"):
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.events().list().execute.return_value = {
            "items": [{
                "id": "evt-1",
                "summary": "Discovery call",
                "start": {"dateTime": "2026-03-06T10:00:00Z"},
                "attendees": [{"email": "contact@example.com"}]
            }]
        }

        from src.google.calendar import get_todays_events
        events = get_todays_events("{}")
        assert len(events) == 1
        assert events[0]["summary"] == "Discovery call"
```

Run: `pytest tests/test_calendar.py -v`
Expected: PASS

**Step 3: Commit**

```bash
git add .
git commit -m "feat: Google Calendar read and create integration"
```

---

## Task 10: Daily Briefing & Scheduler

**Files:**
- Create: `src/scheduler/briefing.py`
- Create: `src/scheduler/scheduler.py`
- Create: `src/ai/briefing_composer.py`
- Modify: `src/main.py`
- Create: `tests/test_briefing.py`

**Step 1: Create `src/ai/briefing_composer.py`**

```python
from anthropic import AsyncAnthropic
from src.config import settings

client = AsyncAnthropic(api_key=settings.anthropic_api_key)

async def compose_briefing(raw_data: dict) -> str:
    """
    raw_data keys: tasks, calendar_events, stagnant_deals, unread_emails
    Returns a human-friendly Telegram message.
    """
    prompt = f"""You are a CRM assistant. Write a concise, friendly morning briefing in plain text (no markdown headers, use simple dashes and newlines).

Data:
- Calendar events today: {raw_data.get('calendar_events', [])}
- Tasks due today: {raw_data.get('tasks', [])}
- Stagnant deals (deal name, days): {raw_data.get('stagnant_deals', [])}
- Unread emails from contacts: {raw_data.get('unread_emails', [])}

Format it as a morning message. Be brief and actionable. Start with "Good morning!"
"""
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text
```

**Step 2: Create `src/scheduler/briefing.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models import User
from src.services.deal_service import get_stagnant_deals
from src.services.task_service import get_tasks_for_user
from src.google.gmail import get_unread_from_contacts
from src.google.calendar import get_todays_events
from src.services.contact_service import list_contacts
from src.ai.briefing_composer import compose_briefing
from src.telegram.sender import send_message

async def send_briefing_to_user(db: AsyncSession, user: User, chat_id: str):
    tasks = await get_tasks_for_user(db, user.id, due_today=True)
    stagnant = await get_stagnant_deals(db)

    calendar_events = []
    unread_emails = []

    if user.calendar_token:
        try:
            calendar_events = get_todays_events(user.calendar_token)
        except Exception:
            pass

    if user.gmail_token:
        contacts = await list_contacts(db)
        contact_emails = [c.email for c in contacts if c.email]
        try:
            unread_emails = get_unread_from_contacts(user.gmail_token, contact_emails[:20])
        except Exception:
            pass

    raw_data = {
        "tasks": [{"description": t.description, "due": str(t.due_date)} for t in tasks],
        "calendar_events": [{"summary": e["summary"], "start": e["start"]} for e in calendar_events],
        "stagnant_deals": [{"deal": f"{d.contact.name}/{d.contact.company}", "days": days} for d, days in stagnant],
        "unread_emails": [{"from": e["from"], "subject": e["subject"]} for e in unread_emails],
    }

    briefing = await compose_briefing(raw_data)
    await send_message(chat_id, briefing)

async def send_daily_briefings():
    """Called by APScheduler at 9am. Sends briefing to all users."""
    from src.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        for user in users:
            try:
                await send_briefing_to_user(db, user, user.telegram_id)
            except Exception as e:
                print(f"Briefing failed for user {user.id}: {e}")
```

**Step 3: Create `src/scheduler/scheduler.py`**

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler()

def start_scheduler():
    from src.scheduler.briefing import send_daily_briefings
    from src.scheduler.alerts import check_deal_health

    scheduler.add_job(send_daily_briefings, CronTrigger(hour=9, minute=0), id="daily_briefing")
    scheduler.add_job(check_deal_health, CronTrigger(hour=9, minute=30), id="deal_health")
    scheduler.start()
```

**Step 4: Create `src/scheduler/alerts.py`**

```python
from src.database import AsyncSessionLocal
from sqlalchemy import select
from src.models import User
from src.services.deal_service import get_stagnant_deals
from src.telegram.sender import send_message

async def check_deal_health():
    async with AsyncSessionLocal() as db:
        stagnant = await get_stagnant_deals(db)
        if not stagnant:
            return
        # Group by owner
        by_owner: dict[int, list] = {}
        for deal, days in stagnant:
            by_owner.setdefault(deal.owner_id, []).append((deal, days))
        for owner_id, items in by_owner.items():
            result = await db.execute(select(User).where(User.id == owner_id))
            owner = result.scalar_one_or_none()
            if not owner:
                continue
            lines = ["Deal health alert:"]
            for deal, days in items:
                lines.append(f"- {deal.contact.name} ({deal.stage.value}) — {days} days without update")
            await send_message(owner.telegram_id, "\n".join(lines))
```

**Step 5: Wire scheduler into `src/main.py`**

```python
from contextlib import asynccontextmanager
from src.scheduler.scheduler import start_scheduler, scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    scheduler.shutdown()

app = FastAPI(title="CRM AI Automation", lifespan=lifespan)
```

**Step 6: Write briefing test**

`tests/test_briefing.py`:
```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

@pytest.mark.asyncio
async def test_compose_briefing_returns_string():
    with patch("src.ai.briefing_composer.client") as mock_client:
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Good morning! Here's your day...")]
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        from src.ai.briefing_composer import compose_briefing
        result = await compose_briefing({"tasks": [], "calendar_events": [], "stagnant_deals": [], "unread_emails": []})
        assert "Good morning" in result
```

Run: `pytest tests/test_briefing.py -v`
Expected: PASS

**Step 7: Commit**

```bash
git add .
git commit -m "feat: daily 9am briefing, deal health alerts, APScheduler"
```

---

## Task 11: Meeting Prep (30-min Reminder)

**Files:**
- Create: `src/scheduler/meeting_prep.py`
- Modify: `src/scheduler/scheduler.py`

**Step 1: Create `src/scheduler/meeting_prep.py`**

```python
from datetime import datetime, timezone, timedelta
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models import User
from src.google.calendar import get_upcoming_events
from src.services.contact_service import find_contact_by_name_or_email
from src.services.deal_service import find_deal_by_contact_query, get_deal_with_context
from src.ai.interpreter import interpret_message
from src.telegram.sender import send_message
from anthropic import AsyncAnthropic
from src.config import settings

client = AsyncAnthropic(api_key=settings.anthropic_api_key)

async def send_meeting_preps():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        for user in users:
            if not user.calendar_token:
                continue
            try:
                events = get_upcoming_events(user.calendar_token, hours_ahead=1)
                for event in events:
                    await prep_for_event(db, user, event)
            except Exception as e:
                print(f"Meeting prep failed for user {user.id}: {e}")

async def prep_for_event(db, user: User, event: dict):
    # Try to find a matching contact by attendee email or event title
    deal = None
    for email in event.get("attendees", []):
        contact = await find_contact_by_name_or_email(db, email)
        if contact:
            deal = await find_deal_by_contact_query(db, contact.name)
            break

    if not deal:
        return  # No tracked contact in this meeting

    deal = await get_deal_with_context(db, deal.id)
    activities_summary = "\n".join([
        f"[{a.type.value}] {a.content[:100]}" for a in sorted(deal.activities, key=lambda x: x.created_at, reverse=True)[:5]
    ])
    open_tasks = [t for t in deal.tasks if not t.done]
    tasks_summary = "\n".join([f"- {t.description}" for t in open_tasks])

    prompt = f"""Write a brief meeting prep note for this upcoming meeting.

Meeting: {event['summary']} at {event['start']}
Contact: {deal.contact.name} ({deal.contact.company})
Deal stage: {deal.stage.value}
Recent activities:
{activities_summary}
Open tasks:
{tasks_summary}
Observations: {deal.observations or 'None'}

Keep it under 150 words. Be direct and actionable."""

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}]
    )
    prep_text = f"Meeting prep — {event['summary']}:\n\n{response.content[0].text}"
    await send_message(user.telegram_id, prep_text)
```

**Step 2: Add meeting prep job to scheduler**

```python
# In src/scheduler/scheduler.py, inside start_scheduler():
from src.scheduler.meeting_prep import send_meeting_preps
scheduler.add_job(send_meeting_preps, CronTrigger(minute="*/30"), id="meeting_prep")
```

**Step 3: Commit**

```bash
git add .
git commit -m "feat: automatic 30-min meeting prep with deal context"
```

---

## Task 12: CSV Import

**Files:**
- Create: `src/services/import_service.py`
- Create: `src/telegram/handlers/import_handler.py`

**Step 1: Create `src/services/import_service.py`**

```python
import csv
import io
from sqlalchemy.ext.asyncio import AsyncSession
from src.models import Contact, Deal, DealStage
from src.services.user_service import get_user_by_telegram_id

EXPECTED_CONTACT_FIELDS = {"name", "email", "company", "role", "phone"}
EXPECTED_DEAL_FIELDS = {"contact_email", "stage", "value", "observations"}

async def import_contacts_csv(db: AsyncSession, csv_content: str) -> tuple[int, list[str]]:
    """Returns (count_imported, errors)."""
    reader = csv.DictReader(io.StringIO(csv_content))
    imported = 0
    errors = []
    for i, row in enumerate(reader, start=2):  # row 1 is header
        name = row.get("name", "").strip()
        if not name:
            errors.append(f"Row {i}: missing name")
            continue
        contact = Contact(
            name=name,
            email=row.get("email", "").strip() or None,
            company=row.get("company", "").strip() or None,
            role=row.get("role", "").strip() or None,
            phone=row.get("phone", "").strip() or None,
        )
        db.add(contact)
        imported += 1
    await db.commit()
    return imported, errors

async def import_deals_csv(db: AsyncSession, csv_content: str, owner_id: int) -> tuple[int, list[str]]:
    """CSV must have: contact_email, stage, value (optional), observations (optional)."""
    from sqlalchemy import select
    reader = csv.DictReader(io.StringIO(csv_content))
    imported = 0
    errors = []
    for i, row in enumerate(reader, start=2):
        contact_email = row.get("contact_email", "").strip()
        stage_str = row.get("stage", "lead").strip().lower()
        try:
            stage = DealStage(stage_str)
        except ValueError:
            errors.append(f"Row {i}: invalid stage '{stage_str}'")
            continue
        result = await db.execute(select(Contact).where(Contact.email == contact_email))
        contact = result.scalar_one_or_none()
        if not contact:
            errors.append(f"Row {i}: contact not found for email '{contact_email}'")
            continue
        value = None
        if row.get("value"):
            try:
                value = float(row["value"])
            except ValueError:
                errors.append(f"Row {i}: invalid value '{row['value']}'")
        deal = Deal(
            contact_id=contact.id,
            owner_id=owner_id,
            stage=stage,
            value=value,
            observations=row.get("observations", "").strip() or None,
        )
        db.add(deal)
        imported += 1
    await db.commit()
    return imported, errors
```

**Step 2: Create `src/telegram/handlers/import_handler.py`**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.import_service import import_contacts_csv, import_deals_csv
from src.services.user_service import get_user_by_telegram_id
from src.telegram.sender import send_message

IMPORT_SESSIONS: dict[str, str] = {}  # telegram_id -> "awaiting_contacts" | "awaiting_deals"

async def handle_import_command(db: AsyncSession, telegram_id: str, chat_id: str):
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user or user.role.value != "admin":
        await send_message(chat_id, "Only admins can import data.")
        return
    IMPORT_SESSIONS[telegram_id] = "awaiting_type"
    await send_message(chat_id, "What do you want to import?\n1. contacts\n2. deals\n\nReply with 'contacts' or 'deals'.")

async def handle_import_data(db: AsyncSession, telegram_id: str, chat_id: str, text: str, user_id: int):
    state = IMPORT_SESSIONS.get(telegram_id)
    if state == "awaiting_type":
        if text.lower() == "contacts":
            IMPORT_SESSIONS[telegram_id] = "awaiting_contacts_csv"
            await send_message(chat_id, "Paste your contacts CSV now.\nRequired columns: name\nOptional: email, company, role, phone")
        elif text.lower() == "deals":
            IMPORT_SESSIONS[telegram_id] = "awaiting_deals_csv"
            await send_message(chat_id, "Paste your deals CSV now.\nRequired: contact_email, stage\nOptional: value, observations")
    elif state == "awaiting_contacts_csv":
        count, errors = await import_contacts_csv(db, text)
        del IMPORT_SESSIONS[telegram_id]
        msg = f"Imported {count} contacts."
        if errors:
            msg += f"\nErrors ({len(errors)}):\n" + "\n".join(errors[:5])
        await send_message(chat_id, msg)
    elif state == "awaiting_deals_csv":
        count, errors = await import_deals_csv(db, text, user_id)
        del IMPORT_SESSIONS[telegram_id]
        msg = f"Imported {count} deals."
        if errors:
            msg += f"\nErrors ({len(errors)}):\n" + "\n".join(errors[:5])
        await send_message(chat_id, msg)
```

**Step 3: Wire import into command handler and message handler**

In `src/telegram/handlers/commands.py`, add to `handle_command`:
```python
elif command == "/import":
    from src.telegram.handlers.import_handler import handle_import_command
    await handle_import_command(db, telegram_id, chat_id)
```

In `src/telegram/handlers/message.py`, add import session check at start of `handle_message`:
```python
from src.telegram.handlers.import_handler import IMPORT_SESSIONS, handle_import_data
if telegram_id in IMPORT_SESSIONS:
    await handle_import_data(db, telegram_id, chat_id, text, user.id)
    return {"ok": True}
```

**Step 4: Commit**

```bash
git add .
git commit -m "feat: CSV import for contacts and deals via Telegram"
```

---

## Task 13: Email Draft & Approval Flow

**Files:**
- Create: `src/ai/email_drafter.py`
- Modify: `src/telegram/handlers/message.py`

**Step 1: Create `src/ai/email_drafter.py`**

```python
from anthropic import AsyncAnthropic
from src.config import settings

client = AsyncAnthropic(api_key=settings.anthropic_api_key)

async def draft_email(deal_context: str, instruction: str) -> dict:
    """Returns {subject, body}."""
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        messages=[{
            "role": "user",
            "content": f"""You are a sales assistant. Draft an email based on this instruction.

Deal context:
{deal_context}

Instruction: {instruction}

Respond with JSON: {{"subject": "...", "body": "..."}}
Keep the body professional, concise, and personalized to the deal context."""
        }]
    )
    import json
    text = response.content[0].text.strip()
    try:
        return json.loads(text)
    except Exception:
        return {"subject": "Follow-up", "body": text}
```

**Step 2: Add pending draft state and approval flow**

In `src/telegram/handlers/message.py`, add a module-level dict:

```python
PENDING_EMAILS: dict[str, dict] = {}  # telegram_id -> {to, subject, body, deal_id}
```

In `handle_message`, add before the main Claude interpreter call:

```python
# Check for email approval
if telegram_id in PENDING_EMAILS:
    pending = PENDING_EMAILS[telegram_id]
    if text.strip().lower() in ("yes", "send", "ok"):
        from src.google.gmail import send_email
        send_email(user.gmail_token, pending["to"], pending["subject"], pending["body"])
        await log_activity(db, pending["deal_id"], ActivityType.email,
                          f"To: {pending['to']}\nSubject: {pending['subject']}\n\n{pending['body']}", user.id)
        del PENDING_EMAILS[telegram_id]
        await send_message(chat_id, "Email sent and logged.")
    else:
        del PENDING_EMAILS[telegram_id]
        await send_message(chat_id, "Email cancelled.")
    return {"ok": True}
```

In the Claude interpreter result handler, add case for `draft_email` action:

```python
elif action == "draft_email":
    deal = await find_deal_by_contact_query(db, data.get("deal_query", ""))
    if deal and user.gmail_token:
        from src.ai.email_drafter import draft_email
        context = f"Contact: {deal.contact.name}, Stage: {deal.stage.value}, Observations: {deal.observations}"
        draft = await draft_email(context, data.get("instruction", "write a follow-up"))
        PENDING_EMAILS[telegram_id] = {
            "to": deal.contact.email,
            "subject": draft["subject"],
            "body": draft["body"],
            "deal_id": deal.id,
        }
        preview = f"Draft email:\n\nTo: {deal.contact.email}\nSubject: {draft['subject']}\n\n{draft['body']}\n\nReply 'yes' to send or anything else to cancel."
        await send_message(chat_id, preview)
        return {"ok": True}
```

Also update the Claude system prompt in `src/ai/prompts.py` to include `draft_email` action:
```
- draft_email: { "deal_query": str, "instruction": str }
```

**Step 3: Commit**

```bash
git add .
git commit -m "feat: email draft and approval flow via Telegram"
```

---

## Task 14: Final Integration Test & Local Run Verification

**Step 1: Run full test suite**

```bash
pytest tests/ -v
```

Expected: All tests PASS.

**Step 2: Start services locally**

```bash
cp .env.example .env
# Fill in ANTHROPIC_API_KEY and GOOGLE credentials in .env
docker compose up
```

**Step 3: Verify health endpoint**

```bash
curl http://localhost:8000/health
```

Expected: `{"status": "ok"}`

**Step 4: Run database migration**

```bash
alembic upgrade head
```

Expected: All tables created.

**Step 5: Test webhook locally (optional with ngrok)**

```bash
ngrok http 8000
# Configure openclaw webhook URL to https://<ngrok-url>/telegram/webhook
```

**Step 6: Final commit**

```bash
git add .
git commit -m "feat: CRM MVP complete — Telegram, Claude, PostgreSQL, Gmail, Calendar"
```

---

## Summary

| Task | Component |
|---|---|
| 1 | Project scaffold, Docker, config |
| 2 | Database models, Alembic migrations |
| 3 | /start command, user registration |
| 4 | Contact, deal, task services |
| 5 | Claude message interpreter |
| 6 | Telegram commands (/pipeline, /deal, /task) |
| 7 | Google OAuth |
| 8 | Gmail read/send |
| 9 | Google Calendar read/create |
| 10 | Daily 9am briefing + deal health alerts |
| 11 | 30-min meeting prep |
| 12 | CSV import |
| 13 | Email draft & approval flow |
| 14 | Final integration test |
