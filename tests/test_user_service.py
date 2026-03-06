import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
from src.models import UserRole


@pytest.mark.asyncio
async def test_first_user_becomes_admin():
    """First registered user should be admin."""
    from src.services.user_service import get_or_create_user

    mock_db = AsyncMock()
    # First execute: user lookup → not found
    # Second execute: count → 0
    mock_db.execute.side_effect = [
        MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
        MagicMock(scalar_one=MagicMock(return_value=0)),
    ]
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    user, is_new = await get_or_create_user(mock_db, "tg-123", "Alice")

    assert is_new is True
    assert user.role == UserRole.admin
    assert user.telegram_id == "tg-123"
    assert user.name == "Alice"


@pytest.mark.asyncio
async def test_second_user_becomes_member():
    """Second registered user should be member."""
    from src.services.user_service import get_or_create_user

    mock_db = AsyncMock()
    mock_db.execute.side_effect = [
        MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
        MagicMock(scalar_one=MagicMock(return_value=1)),  # 1 existing user
    ]
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    user, is_new = await get_or_create_user(mock_db, "tg-456", "Bob")

    assert is_new is True
    assert user.role == UserRole.member


@pytest.mark.asyncio
async def test_existing_user_returned():
    """Existing user should be returned without creating a new one."""
    from src.services.user_service import get_or_create_user

    existing = MagicMock()
    existing.role = UserRole.admin

    mock_db = AsyncMock()
    mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=existing))

    user, is_new = await get_or_create_user(mock_db, "tg-123", "Alice")

    assert is_new is False
    assert user is existing
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_webhook_start_command(monkeypatch):
    """POST /telegram/webhook with /start text should call handle_start."""
    from httpx import AsyncClient, ASGITransport
    from src.main import app

    called = {}

    async def mock_handle_start(db, telegram_id, name, chat_id):
        called["telegram_id"] = telegram_id
        called["name"] = name
        return {"ok": True}

    monkeypatch.setattr("src.telegram.router.handle_start", mock_handle_start)

    payload = {
        "message": {
            "text": "/start",
            "from": {"id": 999, "first_name": "TestUser"},
            "chat": {"id": 999},
        }
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/telegram/webhook", json=payload)

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert called["telegram_id"] == "999"
    assert called["name"] == "TestUser"
