import pytest
from unittest.mock import MagicMock, patch


def test_send_email_returns_message_id():
    """send_email should return the Gmail message ID from the API response."""
    with patch("src.google.gmail.build") as mock_build, \
         patch("src.google.gmail.credentials_from_token") as mock_creds:
        mock_creds.return_value = MagicMock()
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.users().messages().send().execute.return_value = {"id": "msg-abc-123"}

        from src.google.gmail import send_email
        import asyncio
        msg_id = asyncio.run(send_email("{}", "to@example.com", "Hello", "Body text"))

    assert msg_id == "msg-abc-123"


def test_get_unread_from_contacts_empty_list():
    """When no contact emails given, return empty list without calling API."""
    with patch("src.google.gmail.build") as mock_build, \
         patch("src.google.gmail.credentials_from_token"):
        from src.google.gmail import get_unread_from_contacts
        result = get_unread_from_contacts("{}", [])

    mock_build.assert_not_called()
    assert result == []


def test_get_unread_from_contacts_returns_list():
    """Should return parsed email dicts from API response."""
    with patch("src.google.gmail.build") as mock_build, \
         patch("src.google.gmail.credentials_from_token"):
        mock_service = MagicMock()
        mock_build.return_value = mock_service

        # list returns one message
        mock_service.users().messages().list().execute.return_value = {
            "messages": [{"id": "msg-1"}]
        }
        # get returns metadata
        mock_service.users().messages().get().execute.return_value = {
            "payload": {
                "headers": [
                    {"name": "From", "value": "alice@example.com"},
                    {"name": "Subject", "value": "Re: Proposal"},
                    {"name": "Date", "value": "Mon, 1 Jan 2026"},
                ]
            },
            "snippet": "Looks good!",
        }

        from src.google.gmail import get_unread_from_contacts
        result = get_unread_from_contacts("{}", ["alice@example.com"])

    assert len(result) == 1
    assert result[0]["from"] == "alice@example.com"
    assert result[0]["subject"] == "Re: Proposal"
    assert result[0]["snippet"] == "Looks good!"
