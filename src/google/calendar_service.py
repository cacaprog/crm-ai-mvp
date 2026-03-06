from datetime import datetime, timedelta, timezone

from googleapiclient.discovery import build

from src.google.auth import credentials_from_token


def _calendar_service(token_json: str):
    creds = credentials_from_token(token_json)
    return build("calendar", "v3", credentials=creds)


def _parse_event(e: dict) -> dict:
    attendees = [a["email"] for a in e.get("attendees", []) if not a.get("self", False)]
    return {
        "id": e["id"],
        "summary": e.get("summary", "No title"),
        "start": e["start"].get("dateTime", e["start"].get("date")),
        "end": e.get("end", {}).get("dateTime"),
        "attendees": attendees,
    }


def get_todays_events(token_json: str) -> list[dict]:
    """Return all calendar events for today (UTC)."""
    service = _calendar_service(token_json)
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    day_end = now.replace(hour=23, minute=59, second=59, microsecond=0).isoformat()
    result = service.events().list(
        calendarId="primary",
        timeMin=day_start,
        timeMax=day_end,
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    return [_parse_event(e) for e in result.get("items", [])]


def get_upcoming_events(token_json: str, hours_ahead: int = 1) -> list[dict]:
    """Return events starting within the next N hours."""
    service = _calendar_service(token_json)
    now = datetime.now(timezone.utc)
    end = now + timedelta(hours=hours_ahead)
    result = service.events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    return [_parse_event(e) for e in result.get("items", [])]


def create_event(
    token_json: str,
    summary: str,
    start: datetime,
    end: datetime,
    attendee_emails: list[str],
) -> str:
    """Create a calendar event and return its event ID."""
    service = _calendar_service(token_json)
    event_body = {
        "summary": summary,
        "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
        "attendees": [{"email": e} for e in attendee_emails],
    }
    created = service.events().insert(
        calendarId="primary",
        body=event_body,
        sendUpdates="all",
    ).execute()
    return created["id"]
