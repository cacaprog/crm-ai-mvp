import base64
import email as email_lib
from email.message import EmailMessage

from googleapiclient.discovery import build

from src.google.auth import credentials_from_token


def _gmail_service(token_json: str):
    creds = credentials_from_token(token_json)
    return build("gmail", "v1", credentials=creds)


def get_unread_from_contacts(token_json: str, contact_emails: list[str]) -> list[dict]:
    """
    Return unread emails from any of the given contact emails.
    Returns list of {id, from, subject, date, snippet}.
    """
    if not contact_emails:
        return []
    service = _gmail_service(token_json)
    # Build OR query for up to 20 emails
    query_parts = [f"from:{e}" for e in contact_emails[:20]]
    query = "(" + " OR ".join(query_parts) + ") is:unread"
    results = service.users().messages().list(
        userId="me", q=query, maxResults=10
    ).execute()
    messages = results.get("messages", [])
    emails = []
    for m in messages:
        msg = service.users().messages().get(
            userId="me",
            id=m["id"],
            format="metadata",
            metadataHeaders=["From", "Subject", "Date"],
        ).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        emails.append({
            "id": m["id"],
            "from": headers.get("From", ""),
            "subject": headers.get("Subject", ""),
            "date": headers.get("Date", ""),
            "snippet": msg.get("snippet", ""),
        })
    return emails


async def send_email(token_json: str, to: str, subject: str, body: str) -> str:
    """
    Send an email and return the Gmail message ID.
    Note: the Google API client is sync; we call it directly from async context.
    For the MVP this is acceptable (no heavy concurrency).
    """
    service = _gmail_service(token_json)
    message = EmailMessage()
    message.set_content(body)
    message["To"] = to
    message["Subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    sent = service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()
    return sent["id"]
