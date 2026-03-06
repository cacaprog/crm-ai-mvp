import hashlib
import hmac

from fastapi import APIRouter, Header, HTTPException, Request

from src.database import AsyncSessionLocal
from src.telegram.handlers.commands import handle_command
from src.telegram.handlers.message import handle_message
from src.telegram.handlers.start import handle_start

router = APIRouter(prefix="/telegram", tags=["telegram"])


def _verify_signature(body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def _extract_message(payload: dict) -> dict:
    """Normalize openclaw payload to a standard message dict."""
    return payload.get("message", {})


@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_openclaw_signature: str | None = Header(None),
):
    body = await request.body()
    payload = await request.json()

    if x_openclaw_signature:
        from src.config import get_settings
        if not _verify_signature(body, x_openclaw_signature, get_settings().openclaw_webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid signature")

    message = _extract_message(payload)
    text = message.get("text", "").strip()
    from_info = message.get("from", {})
    telegram_id = str(from_info.get("id", ""))
    name = from_info.get("first_name", "User")
    chat_id = str(message.get("chat", {}).get("id", telegram_id))

    if not telegram_id:
        return {"ok": True}

    async with AsyncSessionLocal() as db:
        if text == "/start":
            return await handle_start(db, telegram_id, name, chat_id)
        elif text.startswith("/"):
            return await handle_command(db, telegram_id, chat_id, text)
        else:
            return await handle_message(db, telegram_id, chat_id, text)
