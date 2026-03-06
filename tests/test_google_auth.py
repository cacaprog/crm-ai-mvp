import pytest
from unittest.mock import MagicMock, patch


def test_get_auth_url_contains_google_accounts():
    """get_auth_url should return a URL pointing to Google's OAuth endpoint."""
    with patch("src.google.auth._make_flow") as mock_flow_fn:
        mock_flow = MagicMock()
        mock_flow.authorization_url.return_value = (
            "https://accounts.google.com/o/oauth2/auth?client_id=test&state=42",
            "state-value",
        )
        mock_flow_fn.return_value = mock_flow

        from src.google.auth import get_auth_url
        url = get_auth_url(42)

    assert "accounts.google.com" in url
    assert "42" in url  # user_id is in state param
    mock_flow.authorization_url.assert_called_once_with(
        access_type="offline",
        include_granted_scopes="true",
        state="42",
        prompt="consent",
    )


def test_credentials_from_token_returns_credentials():
    """credentials_from_token should reconstruct a Credentials object."""
    import json
    from unittest.mock import patch

    token_data = {
        "token": "access-token",
        "refresh_token": "refresh-token",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "client-id",
        "client_secret": "client-secret",
        "scopes": ["https://www.googleapis.com/auth/gmail.modify"],
    }

    with patch("src.google.auth.Credentials.from_authorized_user_info") as mock_creds:
        mock_creds.return_value = MagicMock()

        from src.google.auth import credentials_from_token
        result = credentials_from_token(json.dumps(token_data))

    assert result is mock_creds.return_value
    mock_creds.assert_called_once()


@pytest.mark.asyncio
async def test_google_callback_invalid_state():
    """Callback with non-integer state should return 400."""
    from httpx import AsyncClient, ASGITransport
    from src.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/auth/google/callback?code=abc&state=not-a-number")

    assert response.status_code == 400
