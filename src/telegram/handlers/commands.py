from sqlalchemy.ext.asyncio import AsyncSession
from src.telegram.sender import send_message


async def handle_command(db: AsyncSession, telegram_id: str, chat_id: str, text: str) -> dict:
    """Stub — full implementation in Task 6."""
    await send_message(chat_id, f"Command received: {text} (not yet implemented)")
    return {"ok": True}
