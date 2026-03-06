from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import User
from src.telegram.sender import send_message


async def send_meeting_preps() -> None:
    """
    Runs every 30 minutes via APScheduler.
    For each user with a calendar token, checks for events starting in the next 30 min
    and sends a meeting prep brief if the meeting has a tracked contact.
    """
    from src.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        for user in users:
            if not user.calendar_token:
                continue
            try:
                await _check_user_meetings(db, user)
            except Exception as e:
                print(f"Meeting prep failed for user {user.id}: {e}")


async def _check_user_meetings(db: AsyncSession, user: User) -> None:
    from src.google.calendar_service import get_upcoming_events
    events = get_upcoming_events(user.calendar_token, hours_ahead=1)

    for event in events:
        await _prep_for_event(db, user, event)


async def _prep_for_event(db: AsyncSession, user: User, event: dict) -> None:
    from src.services.contact_service import find_contact_by_name_or_email
    from src.services.deal_service import find_deal_by_contact_query, get_deal_with_context

    # Try to match attendees to tracked contacts
    deal = None
    for email in event.get("attendees", []):
        contact = await find_contact_by_name_or_email(db, email)
        if contact:
            deal = await find_deal_by_contact_query(db, contact.name)
            if deal:
                break

    if not deal:
        return  # No tracked contact in this meeting — skip

    deal = await get_deal_with_context(db, deal.id)
    brief = await _compose_meeting_brief(event, deal)
    await send_message(user.telegram_id, brief)


async def _compose_meeting_brief(event: dict, deal) -> str:
    from anthropic import AsyncAnthropic
    from src.config import get_settings

    recent_activities = sorted(
        deal.activities or [], key=lambda a: a.created_at, reverse=True
    )[:5]
    activities_text = "\n".join(
        f"  [{a.type.value}] {a.content[:100]}" for a in recent_activities
    ) or "  (none)"

    open_tasks = [t for t in (deal.tasks or []) if not t.done]
    tasks_text = "\n".join(f"  - {t.description}" for t in open_tasks) or "  (none)"

    prompt = (
        f"Write a brief meeting prep note (under 150 words) for this upcoming meeting.\n\n"
        f"Meeting: {event.get('summary', 'Meeting')} at {event.get('start', 'soon')}\n"
        f"Contact: {deal.contact.name} ({deal.contact.company or 'N/A'})\n"
        f"Deal stage: {deal.stage.value}\n"
        f"Deal value: {'${:,.0f}'.format(deal.value) if deal.value else 'N/A'}\n"
        f"Recent activities:\n{activities_text}\n"
        f"Open tasks:\n{tasks_text}\n"
        f"Observations: {deal.observations or 'None'}\n\n"
        "Be direct and actionable. Focus on what to know and what to achieve."
    )

    client = AsyncAnthropic(api_key=get_settings().anthropic_api_key)
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    summary = event.get("summary", "Meeting")
    return f"Meeting prep — {summary}:\n\n{response.content[0].text}"
