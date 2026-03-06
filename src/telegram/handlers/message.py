from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.interpreter import interpret_message
from src.ai.prompts import build_context
from src.models import ActivityType, DealStage
from src.services.contact_service import create_contact
from src.services.deal_service import (
    find_deal_by_contact_query,
    list_open_deals,
    log_activity,
    update_deal_stage,
)
from src.services.task_service import create_task, get_tasks_for_user
from src.services.user_service import get_user_by_telegram_id
from src.telegram.sender import send_message

# In-memory state for pending email approvals: telegram_id -> pending draft dict
PENDING_EMAILS: dict[str, dict] = {}


async def handle_message(db: AsyncSession, telegram_id: str, chat_id: str, text: str) -> dict:
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        await send_message(chat_id, "Please run /start first.")
        return {"ok": True}

    # Handle pending email approval flow
    if telegram_id in PENDING_EMAILS:
        return await _handle_email_approval(db, telegram_id, chat_id, text, user)

    # Handle active import session
    from src.telegram.handlers.import_handler import IMPORT_SESSIONS, handle_import_message
    if telegram_id in IMPORT_SESSIONS:
        await handle_import_message(db, telegram_id, chat_id, text, user.id)
        return {"ok": True}

    # Build context for Claude
    deals = await list_open_deals(db)
    tasks = await get_tasks_for_user(db, user.id)
    context = build_context(deals, tasks)

    # Ask Claude to interpret
    result = await interpret_message(text, context)
    action = result.get("action", "unknown")
    data = result.get("data", {})
    reply = result.get("reply", "Done.")

    if action == "log_note":
        deal = await find_deal_by_contact_query(db, data.get("deal_query", ""))
        if deal:
            await log_activity(db, deal.id, ActivityType.note, data.get("content", text), user.id)
        else:
            reply = f"Could not find an open deal matching '{data.get('deal_query', '')}'."

    elif action == "create_task":
        deal_id = None
        if data.get("deal_query"):
            deal = await find_deal_by_contact_query(db, data["deal_query"])
            if deal:
                deal_id = deal.id
        due = None
        if data.get("due_date"):
            try:
                due = datetime.fromisoformat(data["due_date"])
            except ValueError:
                pass
        await create_task(db, data.get("description", text), user.id, deal_id, due)

    elif action == "update_stage":
        deal = await find_deal_by_contact_query(db, data.get("deal_query", ""))
        if deal:
            try:
                new_stage = DealStage(data["new_stage"])
                await update_deal_stage(db, deal, new_stage)
            except ValueError:
                reply = f"Unknown stage: {data.get('new_stage')}."
        else:
            reply = f"Could not find an open deal matching '{data.get('deal_query', '')}'."

    elif action == "create_contact":
        await create_contact(
            db,
            name=data.get("name", ""),
            email=data.get("email"),
            company=data.get("company"),
            role=data.get("role"),
        )

    elif action == "create_deal":
        from src.models import Deal
        from src.services.contact_service import find_contact_by_name_or_email
        contact = await find_contact_by_name_or_email(db, data.get("contact_query", ""))
        if contact:
            try:
                stage = DealStage(data.get("stage", "lead"))
            except ValueError:
                stage = DealStage.lead
            deal = Deal(contact_id=contact.id, owner_id=user.id, stage=stage)
            db.add(deal)
            await db.commit()
        else:
            reply = f"Could not find contact matching '{data.get('contact_query', '')}'."

    elif action == "draft_email":
        deal = await find_deal_by_contact_query(db, data.get("deal_query", ""))
        if deal and user.gmail_token:
            await _start_email_draft(db, telegram_id, chat_id, deal, data.get("instruction", "write a follow-up"), user)
            return {"ok": True}
        elif not user.gmail_token:
            reply = "You need to connect Gmail first. Use /connect-google."
        else:
            reply = f"Could not find an open deal matching '{data.get('deal_query', '')}'."

    await send_message(chat_id, reply)
    return {"ok": True}


async def _start_email_draft(db, telegram_id: str, chat_id: str, deal, instruction: str, user) -> None:
    from src.ai.email_drafter import draft_email  # imported here — Task 13
    deal_context = (
        f"Contact: {deal.contact.name} ({deal.contact.company})\n"
        f"Stage: {deal.stage.value}\n"
        f"Observations: {deal.observations or 'None'}"
    )
    draft = await draft_email(deal_context, instruction)
    PENDING_EMAILS[telegram_id] = {
        "to": deal.contact.email,
        "subject": draft["subject"],
        "body": draft["body"],
        "deal_id": deal.id,
    }
    preview = (
        f"Draft email:\n\n"
        f"To: {deal.contact.email}\n"
        f"Subject: {draft['subject']}\n\n"
        f"{draft['body']}\n\n"
        f"Reply 'yes' to send or anything else to cancel."
    )
    await send_message(chat_id, preview)


async def _handle_email_approval(db, telegram_id: str, chat_id: str, text: str, user) -> dict:
    pending = PENDING_EMAILS.pop(telegram_id)
    if text.strip().lower() in ("yes", "send", "ok", "y"):
        if user.gmail_token:
            from src.google.gmail import send_email  # Task 8
            await send_email(user.gmail_token, pending["to"], pending["subject"], pending["body"])
            if pending.get("deal_id"):
                content = f"To: {pending['to']}\nSubject: {pending['subject']}\n\n{pending['body']}"
                await log_activity(db, pending["deal_id"], ActivityType.email, content, user.id)
            await send_message(chat_id, "Email sent and logged.")
        else:
            await send_message(chat_id, "Gmail not connected. Use /connect-google.")
    else:
        await send_message(chat_id, "Email cancelled.")
    return {"ok": True}
