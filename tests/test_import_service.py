import pytest


@pytest.mark.asyncio
async def test_import_contacts_csv_success():
    from unittest.mock import AsyncMock, MagicMock, patch
    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()

    csv_content = "name,email,company\nAlice Smith,alice@acme.com,Acme Corp\nBob Jones,,\n"

    from src.services.import_service import import_contacts_csv
    count, errors = await import_contacts_csv(db, csv_content)

    assert count == 2
    assert errors == []
    assert db.add.call_count == 2


@pytest.mark.asyncio
async def test_import_contacts_csv_missing_name():
    from unittest.mock import AsyncMock, MagicMock
    db = AsyncMock()
    db.add = MagicMock()

    csv_content = "name,email\n,alice@acme.com\n"

    from src.services.import_service import import_contacts_csv
    count, errors = await import_contacts_csv(db, csv_content)

    assert count == 0
    assert len(errors) == 1
    assert "missing required field" in errors[0]


@pytest.mark.asyncio
async def test_import_deals_csv_invalid_stage():
    from unittest.mock import AsyncMock, MagicMock
    db = AsyncMock()

    csv_content = "contact_email,stage\nalice@acme.com,invalid_stage\n"

    from src.services.import_service import import_deals_csv
    count, errors = await import_deals_csv(db, csv_content, owner_id=1)

    assert count == 0
    assert any("invalid stage" in e for e in errors)


@pytest.mark.asyncio
async def test_draft_email_returns_subject_and_body():
    from unittest.mock import AsyncMock, MagicMock, patch

    with patch("src.ai.email_drafter.AsyncAnthropic") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.content = [
            MagicMock(text='{"subject": "Following up", "body": "Hi Alice, just checking in..."}')
        ]
        mock_client.messages.create = AsyncMock(return_value=mock_response)

        from src.ai.email_drafter import draft_email
        result = await draft_email("Contact: Alice / Acme, Stage: proposal", "follow-up")

    assert result["subject"] == "Following up"
    assert "Alice" in result["body"]
