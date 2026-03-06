from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models import User
from src.services.deal_service import get_stagnant_deals
from src.services.task_service import get_tasks_for_user
from src.services.contact_service import list_contacts
from src.ai.briefing_composer import compose_briefing
from src.telegram.sender import send_message


async def send_briefing_to_user(db: AsyncSession, user: User, chat_id: str) -> None:
    """Compose and send the daily briefing for a single user."""
    tasks = await get_tasks_for_user(db, user.id, due_today=True)
    stagnant = await get_stagnant_deals(db)

    calendar_events = []
    unread_emails = []

    if user.calendar_token:
        try:
            from src.google.calendar_service import get_todays_events
            calendar_events = get_todays_events(user.calendar_token)
        except Exception as e:
            print(f"Calendar fetch failed for user {user.id}: {e}")

    if user.gmail_token:
        try:
            contacts = await list_contacts(db)
            contact_emails = [c.email for c in contacts if c.email]
            from src.google.gmail import get_unread_from_contacts
            unread_emails = get_unread_from_contacts(user.gmail_token, contact_emails)
        except Exception as e:
            print(f"Gmail fetch failed for user {user.id}: {e}")

    raw_data = {
        "tasks": [
            {"description": t.description, "due": t.due_date.isoformat() if t.due_date else None}
            for t in tasks
        ],
        "calendar_events": [
            {"summary": e.get("summary"), "start": e.get("start")}
            for e in calendar_events
        ],
        "stagnant_deals": [
            {
                "deal": f"{deal.contact.name} / {deal.contact.company or ''}",
                "days": days,
            }
            for deal, days in stagnant
        ],
        "unread_emails": [
            {"from": e.get("from"), "subject": e.get("subject")}
            for e in unread_emails
        ],
    }

    briefing_text = await compose_briefing(raw_data)
    await send_message(chat_id, briefing_text)


async def send_daily_briefings() -> None:
    """
    Called by APScheduler at 9am.
    Sends a personalized briefing to every registered user.
    """
    from src.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        for user in users:
            try:
                await send_briefing_to_user(db, user, user.telegram_id)
            except Exception as e:
                print(f"Daily briefing failed for user {user.id}: {e}")
