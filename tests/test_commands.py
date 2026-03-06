import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.models import DealStage


@pytest.mark.asyncio
async def test_pipeline_empty(monkeypatch):
    """When no open deals, /pipeline sends 'No open deals.'"""
    from src.telegram.handlers.commands import handle_command

    monkeypatch.setattr("src.telegram.handlers.commands.list_open_deals", AsyncMock(return_value=[]))
    monkeypatch.setattr(
        "src.telegram.handlers.commands.get_user_by_telegram_id",
        AsyncMock(return_value=MagicMock(id=1)),
    )

    sent = []

    async def mock_send(chat_id, text):
        sent.append(text)

    monkeypatch.setattr("src.telegram.handlers.commands.send_message", mock_send)

    db = AsyncMock()
    await handle_command(db, "tg-1", "chat-1", "/pipeline")

    assert any("No open deals" in m for m in sent)


@pytest.mark.asyncio
async def test_pipeline_shows_deals(monkeypatch):
    """When deals exist, /pipeline lists them by stage."""
    from src.telegram.handlers.commands import handle_command

    mock_deal = MagicMock()
    mock_deal.stage = DealStage.proposal
    mock_deal.contact.name = "Alice"
    mock_deal.contact.company = "Acme"
    mock_deal.owner.name = "Bob"
    mock_deal.value = 10000.0

    monkeypatch.setattr("src.telegram.handlers.commands.list_open_deals", AsyncMock(return_value=[mock_deal]))
    monkeypatch.setattr(
        "src.telegram.handlers.commands.get_user_by_telegram_id",
        AsyncMock(return_value=MagicMock(id=1)),
    )

    sent = []

    async def mock_send(chat_id, text):
        sent.append(text)

    monkeypatch.setattr("src.telegram.handlers.commands.send_message", mock_send)

    db = AsyncMock()
    await handle_command(db, "tg-1", "chat-1", "/pipeline")

    output = "\n".join(sent)
    assert "Alice" in output
    assert "PROPOSAL" in output


@pytest.mark.asyncio
async def test_deal_no_args(monkeypatch):
    """/deal with no args sends usage hint."""
    from src.telegram.handlers.commands import handle_command

    monkeypatch.setattr(
        "src.telegram.handlers.commands.get_user_by_telegram_id",
        AsyncMock(return_value=MagicMock(id=1)),
    )

    sent = []

    async def mock_send(chat_id, text):
        sent.append(text)

    monkeypatch.setattr("src.telegram.handlers.commands.send_message", mock_send)

    db = AsyncMock()
    await handle_command(db, "tg-1", "chat-1", "/deal")

    assert any("Usage" in m for m in sent)


@pytest.mark.asyncio
async def test_task_creates_task(monkeypatch):
    """/task [desc] creates a task and confirms."""
    from src.telegram.handlers.commands import handle_command

    mock_task = MagicMock()
    mock_task.description = "Call Alice tomorrow"

    monkeypatch.setattr(
        "src.telegram.handlers.commands.get_user_by_telegram_id",
        AsyncMock(return_value=MagicMock(id=1)),
    )
    monkeypatch.setattr(
        "src.telegram.handlers.commands.create_task",
        AsyncMock(return_value=mock_task),
    )

    sent = []

    async def mock_send(chat_id, text):
        sent.append(text)

    monkeypatch.setattr("src.telegram.handlers.commands.send_message", mock_send)

    db = AsyncMock()
    await handle_command(db, "tg-1", "chat-1", "/task Call Alice tomorrow")

    assert any("Task created" in m for m in sent)


@pytest.mark.asyncio
async def test_unknown_command(monkeypatch):
    """/xyz sends the help list."""
    from src.telegram.handlers.commands import handle_command

    monkeypatch.setattr(
        "src.telegram.handlers.commands.get_user_by_telegram_id",
        AsyncMock(return_value=MagicMock(id=1)),
    )

    sent = []

    async def mock_send(chat_id, text):
        sent.append(text)

    monkeypatch.setattr("src.telegram.handlers.commands.send_message", mock_send)

    db = AsyncMock()
    await handle_command(db, "tg-1", "chat-1", "/xyz")

    assert any("/pipeline" in m for m in sent)
