from sqlalchemy.ext.asyncio import AsyncSession
from src.telegram.sender import send_message


async def handle_message(db: AsyncSession, telegram_id: str, chat_id: str, text: str) -> dict:
    """Stub — full implementation in Task 5."""
    await send_message(chat_id, "Message received (AI interpreter not yet implemented)")
    return {"ok": True}
