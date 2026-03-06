import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_compose_briefing_returns_string():
    """compose_briefing should return a non-empty string starting with Good morning."""
    with patch("src.ai.briefing_composer.AsyncAnthropic") as mock_anthropic_cls:
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Good morning! Here's your day.")]
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        from src.ai.briefing_composer import compose_briefing
        result = await compose_briefing({
            "tasks": [{"description": "Call Alice", "due": None}],
            "calendar_events": [{"summary": "Meeting", "start": "10:00"}],
            "stagnant_deals": [{"deal": "Alice / Acme", "days": 8}],
            "unread_emails": [{"from": "alice@acme.com", "subject": "Re: Proposal"}],
        })

    assert isinstance(result, str)
    assert "Good morning" in result


@pytest.mark.asyncio
async def test_send_briefing_to_user_no_tokens(monkeypatch):
    """User with no Gmail/Calendar tokens should still get a briefing (empty data)."""
    user = MagicMock()
    user.id = 1
    user.telegram_id = "tg-123"
    user.calendar_token = None
    user.gmail_token = None

    monkeypatch.setattr(
        "src.scheduler.briefing.get_tasks_for_user",
        AsyncMock(return_value=[]),
    )
    monkeypatch.setattr(
        "src.scheduler.briefing.get_stagnant_deals",
        AsyncMock(return_value=[]),
    )
    monkeypatch.setattr(
        "src.scheduler.briefing.compose_briefing",
        AsyncMock(return_value="Good morning! Nothing urgent today."),
    )

    sent = []
    monkeypatch.setattr(
        "src.scheduler.briefing.send_message",
        AsyncMock(side_effect=lambda chat_id, text: sent.append(text)),
    )

    from src.scheduler.briefing import send_briefing_to_user
    db = AsyncMock()
    await send_briefing_to_user(db, user, "tg-123")

    assert len(sent) == 1
    assert "Good morning" in sent[0]


@pytest.mark.asyncio
async def test_send_daily_briefings_calls_each_user(monkeypatch):
    """send_daily_briefings should call send_briefing_to_user for each user."""
    mock_user_1 = MagicMock()
    mock_user_1.id = 1
    mock_user_1.telegram_id = "tg-1"
    mock_user_2 = MagicMock()
    mock_user_2.id = 2
    mock_user_2.telegram_id = "tg-2"

    called_for = []

    async def mock_send_briefing(db, user, chat_id):
        called_for.append(user.id)

    monkeypatch.setattr("src.scheduler.briefing.send_briefing_to_user", mock_send_briefing)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_user_1, mock_user_2]
    mock_db.execute = AsyncMock(return_value=mock_result)

    from unittest.mock import patch
    with patch("src.database.AsyncSessionLocal") as mock_session:
        mock_session.return_value.__aenter__ = AsyncMock(return_value=mock_db)
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        from src.scheduler.briefing import send_daily_briefings
        await send_daily_briefings()

    assert sorted(called_for) == [1, 2]
