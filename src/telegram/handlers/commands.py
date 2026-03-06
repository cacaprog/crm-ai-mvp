from sqlalchemy.ext.asyncio import AsyncSession

from src.models import DealStage
from src.services.deal_service import find_deal_by_contact_query, list_open_deals
from src.services.task_service import create_task
from src.services.user_service import get_user_by_telegram_id
from src.telegram.sender import send_message

# Stage display order (open stages only)
STAGE_ORDER = [
    DealStage.lead,
    DealStage.discovery,
    DealStage.validation,
    DealStage.scoping,
    DealStage.proposal,
    DealStage.legal,
]


async def handle_command(db: AsyncSession, telegram_id: str, chat_id: str, text: str) -> dict:
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        await send_message(chat_id, "Please run /start first.")
        return {"ok": True}

    parts = text.strip().split(maxsplit=1)
    command = parts[0].lower()
    args = parts[1].strip() if len(parts) > 1 else ""

    if command == "/pipeline":
        await _cmd_pipeline(db, chat_id)

    elif command == "/deal":
        await _cmd_deal(db, chat_id, args)

    elif command == "/task":
        await _cmd_task(db, chat_id, user, args)

    elif command == "/briefing":
        # Briefing composer is implemented in Task 10.
        # Import here to avoid circular imports at module load time.
        try:
            from src.scheduler.briefing import send_briefing_to_user
            await send_briefing_to_user(db, user, chat_id)
        except ImportError:
            await send_message(chat_id, "Briefing not yet available.")

    elif command == "/connect-google":
        try:
            from src.google.auth import get_auth_url
            url = get_auth_url(user.id)
            await send_message(chat_id, f"Connect your Google account:\n{url}")
        except ImportError:
            await send_message(chat_id, "Google integration not yet available.")

    elif command == "/import":
        try:
            from src.telegram.handlers.import_handler import handle_import_command
            await handle_import_command(db, telegram_id, chat_id)
        except ImportError:
            await send_message(chat_id, "Import not yet available.")

    else:
        await send_message(
            chat_id,
            "Unknown command. Available commands:\n"
            "/pipeline — view all open deals\n"
            "/deal [name] — view deal details\n"
            "/task [description] — create a task\n"
            "/briefing — get your daily briefing now\n"
            "/connect-google — link Gmail & Calendar\n"
            "/import — import contacts or deals from CSV",
        )

    return {"ok": True}


async def _cmd_pipeline(db: AsyncSession, chat_id: str) -> None:
    deals = await list_open_deals(db)
    if not deals:
        await send_message(chat_id, "No open deals.")
        return

    by_stage: dict[DealStage, list] = {s: [] for s in STAGE_ORDER}
    for deal in deals:
        if deal.stage in by_stage:
            by_stage[deal.stage].append(deal)

    lines = ["--- PIPELINE ---"]
    for stage in STAGE_ORDER:
        stage_deals = by_stage[stage]
        if not stage_deals:
            continue
        lines.append(f"\n[{stage.value.upper()}]")
        for d in stage_deals:
            contact = d.contact
            owner = d.owner
            name = contact.name if contact else "?"
            company = contact.company or ""
            owner_name = owner.name if owner else "?"
            val = f" (${d.value:,.0f})" if d.value else ""
            lines.append(f"  - {name} / {company}{val} @{owner_name}")

    await send_message(chat_id, "\n".join(lines))


async def _cmd_deal(db: AsyncSession, chat_id: str, query: str) -> None:
    if not query:
        await send_message(chat_id, "Usage: /deal [contact or company name]")
        return

    deal = await find_deal_by_contact_query(db, query)
    if not deal:
        await send_message(chat_id, f"No open deal found for '{query}'.")
        return

    # Load full context (activities + tasks)
    from src.services.deal_service import get_deal_with_context
    deal = await get_deal_with_context(db, deal.id)

    contact = deal.contact
    lines = [
        f"--- {contact.name} ---",
        f"Company: {contact.company or 'N/A'}",
        f"Role: {contact.role or 'N/A'}",
        f"Email: {contact.email or 'N/A'}",
        f"Stage: {deal.stage.value}",
        f"Value: ${deal.value:,.0f}" if deal.value else "Value: N/A",
        f"Owner: {deal.owner.name}",
    ]
    if deal.observations:
        lines.append(f"Observations: {deal.observations}")

    if deal.activities:
        recent = sorted(deal.activities, key=lambda a: a.created_at, reverse=True)[:5]
        lines.append("\nRecent activities:")
        for a in recent:
            lines.append(f"  [{a.type.value}] {a.content[:80]}")

    open_tasks = [t for t in deal.tasks if not t.done]
    if open_tasks:
        lines.append("\nOpen tasks:")
        for t in open_tasks:
            due = f" (due: {t.due_date.date()})" if t.due_date else ""
            lines.append(f"  - {t.description}{due}")

    await send_message(chat_id, "\n".join(lines))


async def _cmd_task(db: AsyncSession, chat_id: str, user, args: str) -> None:
    if not args:
        await send_message(chat_id, "Usage: /task [description]")
        return
    task = await create_task(db, description=args, assigned_to=user.id)
    await send_message(chat_id, f"Task created: {task.description}")
