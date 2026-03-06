from sqlalchemy.ext.asyncio import AsyncSession
from src.services.user_service import get_or_create_user
from src.telegram.sender import send_message


async def handle_start(db: AsyncSession, telegram_id: str, name: str, chat_id: str) -> dict:
    user, is_new = await get_or_create_user(db, telegram_id, name)
    if is_new:
        role_label = "You are the admin." if user.role.value == "admin" else "You joined as a member."
        text = (
            f"Welcome to your CRM, {name}! {role_label}\n\n"
            "Use /connect-google to link Gmail & Calendar.\n"
            "Use /pipeline to see your deals."
        )
    else:
        text = f"Welcome back, {name}!"
    await send_message(chat_id, text)
    return {"ok": True}
