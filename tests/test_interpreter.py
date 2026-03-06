import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_interpret_log_note():
    """Claude returns a log_note action."""
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(
            text='{"action":"log_note","data":{"deal_query":"Acme","content":"Liked the proposal"},"reply":"Note logged."}'
        )
    ]

    with patch("src.ai.interpreter._get_client") as mock_client_fn:
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_client_fn.return_value = mock_client

        from src.ai.interpreter import interpret_message
        result = await interpret_message("Add note on Acme — liked the proposal", "context here")

    assert result["action"] == "log_note"
    assert result["data"]["deal_query"] == "Acme"
    assert result["reply"] == "Note logged."


@pytest.mark.asyncio
async def test_interpret_handles_bad_json():
    """When Claude returns non-JSON, interpreter returns unknown action."""
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Sorry I cannot help with that.")]

    with patch("src.ai.interpreter._get_client") as mock_client_fn:
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_client_fn.return_value = mock_client

        from src.ai.interpreter import interpret_message
        result = await interpret_message("some message", "context")

    assert result["action"] == "unknown"
    assert "reply" in result


@pytest.mark.asyncio
async def test_interpret_strips_markdown_fences():
    """When Claude wraps JSON in ```json ``` code fences, they are stripped."""
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text='```json\n{"action":"answer","data":{"text":"Hi"},"reply":"Hi"}\n```')
    ]

    with patch("src.ai.interpreter._get_client") as mock_client_fn:
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_client_fn.return_value = mock_client

        from src.ai.interpreter import interpret_message
        result = await interpret_message("hello", "context")

    assert result["action"] == "answer"


@pytest.mark.asyncio
async def test_build_context_includes_deals_and_tasks():
    """build_context produces a string with pipeline and tasks sections."""
    from src.ai.prompts import build_context

    mock_deal = MagicMock()
    mock_deal.contact.name = "Alice"
    mock_deal.contact.company = "Acme"
    mock_deal.owner.name = "Bob"
    mock_deal.stage.value = "proposal"
    mock_deal.value = 5000.0

    mock_task = MagicMock()
    mock_task.description = "Follow up with Alice"
    mock_task.due_date = None

    context = build_context([mock_deal], [mock_task])

    assert "Alice" in context
    assert "Acme" in context
    assert "proposal" in context
    assert "Follow up with Alice" in context
