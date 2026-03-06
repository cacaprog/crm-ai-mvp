import httpx
from src.config import get_settings


OPENCLAW_SEND_URL = "https://api.openclaw.ai/v1/send"


async def send_message(chat_id: str, text: str) -> None:
    """Send a message to a Telegram chat via openclaw."""
    settings = get_settings()
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            await client.post(
                OPENCLAW_SEND_URL,
                headers={"Authorization": f"Bearer {settings.openclaw_webhook_secret}"},
                json={"chat_id": chat_id, "text": text},
            )
        except httpx.HTTPError:
            # Log but don't crash — message delivery failure shouldn't break the webhook response
            pass
