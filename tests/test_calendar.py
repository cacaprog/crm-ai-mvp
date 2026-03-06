import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch


def test_get_todays_events_returns_parsed_list():
    """get_todays_events should return a list of parsed event dicts."""
    with patch("src.google.calendar_service.build") as mock_build, \
         patch("src.google.calendar_service.credentials_from_token"):
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.events().list().execute.return_value = {
            "items": [
                {
                    "id": "evt-1",
                    "summary": "Discovery call",
                    "start": {"dateTime": "2026-03-06T10:00:00Z"},
                    "end": {"dateTime": "2026-03-06T11:00:00Z"},
                    "attendees": [
                        {"email": "alice@example.com", "self": False},
                        {"email": "me@mycompany.com", "self": True},
                    ],
                }
            ]
        }

        from src.google.calendar_service import get_todays_events
        events = get_todays_events("{}")

    assert len(events) == 1
    assert events[0]["summary"] == "Discovery call"
    assert events[0]["attendees"] == ["alice@example.com"]  # self=True filtered out


def test_get_upcoming_events_empty():
    """When no upcoming events, return empty list."""
    with patch("src.google.calendar_service.build") as mock_build, \
         patch("src.google.calendar_service.credentials_from_token"):
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.events().list().execute.return_value = {"items": []}

        from src.google.calendar_service import get_upcoming_events
        events = get_upcoming_events("{}", hours_ahead=1)

    assert events == []


def test_create_event_returns_id():
    """create_event should return the event ID from the API."""
    with patch("src.google.calendar_service.build") as mock_build, \
         patch("src.google.calendar_service.credentials_from_token"):
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        mock_service.events().insert().execute.return_value = {"id": "new-event-id"}

        from src.google.calendar_service import create_event
        event_id = create_event(
            "{}",
            "Demo meeting",
            datetime(2026, 3, 7, 10, 0, tzinfo=timezone.utc),
            datetime(2026, 3, 7, 11, 0, tzinfo=timezone.utc),
            ["alice@example.com"],
        )

    assert event_id == "new-event-id"
