import json

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select

from src.database import AsyncSessionLocal
from src.google.auth import exchange_code
from src.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google/callback")
async def google_callback(code: str, state: str):
    """
    OAuth callback. Google redirects here after user consents.
    `state` contains the user_id.
    `code` is the authorization code to exchange for tokens.
    """
    try:
        user_id = int(state)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid state parameter")

    try:
        token = exchange_code(code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {exc}")

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        token_json = json.dumps(token)
        user.gmail_token = token_json
        user.calendar_token = token_json
        await db.commit()

    return {
        "message": "Google account connected successfully! You can close this tab and return to Telegram."
    }
