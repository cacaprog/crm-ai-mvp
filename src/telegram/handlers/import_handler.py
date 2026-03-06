from sqlalchemy.ext.asyncio import AsyncSession

from src.services.import_service import import_contacts_csv, import_deals_csv
from src.services.user_service import get_user_by_telegram_id
from src.telegram.sender import send_message

# In-memory state for multi-step import conversation
# telegram_id -> "awaiting_type" | "awaiting_contacts_csv" | "awaiting_deals_csv"
IMPORT_SESSIONS: dict[str, str] = {}


async def handle_import_command(db: AsyncSession, telegram_id: str, chat_id: str) -> None:
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user or user.role.value != "admin":
        await send_message(chat_id, "Only admins can import data.")
        return
    IMPORT_SESSIONS[telegram_id] = "awaiting_type"
    await send_message(
        chat_id,
        "What do you want to import?\n"
        "Reply with:\n"
        "  contacts — import contacts CSV\n"
        "  deals — import deals CSV",
    )


async def handle_import_message(
    db: AsyncSession, telegram_id: str, chat_id: str, text: str, user_id: int
) -> bool:
    """
    Handle a message that is part of an import session.
    Returns True if the message was consumed by the import flow, False otherwise.
    """
    state = IMPORT_SESSIONS.get(telegram_id)
    if state is None:
        return False

    if state == "awaiting_type":
        choice = text.strip().lower()
        if choice == "contacts":
            IMPORT_SESSIONS[telegram_id] = "awaiting_contacts_csv"
            await send_message(
                chat_id,
                "Paste your contacts CSV now.\n"
                "Required column: name\n"
                "Optional columns: email, company, role, phone, linkedin_url",
            )
        elif choice == "deals":
            IMPORT_SESSIONS[telegram_id] = "awaiting_deals_csv"
            await send_message(
                chat_id,
                "Paste your deals CSV now.\n"
                "Required columns: contact_email, stage\n"
                "Optional columns: value, observations, product_description\n"
                "Valid stages: lead, discovery, validation, scoping, proposal, legal, closed_win, closed_lost",
            )
        else:
            await send_message(chat_id, "Please reply with 'contacts' or 'deals'.")
        return True

    elif state == "awaiting_contacts_csv":
        del IMPORT_SESSIONS[telegram_id]
        count, errors = await import_contacts_csv(db, text)
        msg = f"Imported {count} contacts."
        if errors:
            msg += f"\n\nErrors ({len(errors)}):\n" + "\n".join(errors[:5])
            if len(errors) > 5:
                msg += f"\n... and {len(errors) - 5} more errors."
        await send_message(chat_id, msg)
        return True

    elif state == "awaiting_deals_csv":
        del IMPORT_SESSIONS[telegram_id]
        count, errors = await import_deals_csv(db, text, user_id)
        msg = f"Imported {count} deals."
        if errors:
            msg += f"\n\nErrors ({len(errors)}):\n" + "\n".join(errors[:5])
            if len(errors) > 5:
                msg += f"\n... and {len(errors) - 5} more errors."
        await send_message(chat_id, msg)
        return True

    return False
