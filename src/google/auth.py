import json

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from src.config import get_settings

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar.events",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
]


def _make_flow() -> Flow:
    settings = get_settings()
    return Flow.from_client_config(
        {
            "web": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.google_redirect_uri],
            }
        },
        scopes=SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )


def get_auth_url(user_id: int) -> str:
    """Generate the Google OAuth consent URL for a given user."""
    flow = _make_flow()
    url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        state=str(user_id),
        prompt="consent",
    )
    return url


def exchange_code(code: str) -> dict:
    """Exchange an authorization code for credentials. Returns token dict."""
    flow = _make_flow()
    flow.fetch_token(code=code)
    return json.loads(flow.credentials.to_json())


def credentials_from_token(token_json: str) -> Credentials:
    """Reconstruct Google Credentials from stored JSON string."""
    return Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)
