"""Sign-in with Google and Microsoft: who gets in, and where everyone else lands."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import jwt
import pytest

from app.api import oauth

CLIENT = "client-id"


class _Answer:
    def __init__(self, status_code: int, claims: dict):
        self.status_code = status_code
        self._claims = claims

    def json(self) -> dict:
        return {"id_token": jwt.encode(self._claims, "k" * 32, algorithm="HS256")}


@pytest.fixture
def ready(monkeypatch):
    for name in ("google", "microsoft"):
        monkeypatch.setattr(oauth.settings, f"{name}_client_id", CLIENT)
        monkeypatch.setattr(oauth.settings, f"{name}_client_secret", "secret")
    monkeypatch.setattr(oauth.settings, "oauth_redirect_base", "https://crm.example")


def _callback(client, monkeypatch, provider: str, claims: dict, status: int = 200):
    async def post(self, url, data):
        return _Answer(status, {"aud": CLIENT, "name": "Test", **claims})

    signed_in: list[str] = []

    async def complete(request, db, email, **_):
        signed_in.append(email)
        return oauth._back_to_login("seen")

    monkeypatch.setattr(oauth.httpx.AsyncClient, "post", post)
    monkeypatch.setattr(oauth, "_complete_login", complete)
    cookie = {"google": "google_oauth_state", "microsoft": "ms_oauth_state"}[provider]
    answer = client.get(
        f"/api/auth/oauth/{provider}/callback?code=c&state=s",
        headers={"Cookie": f"{cookie}=s"},
        follow_redirects=False,
    )
    return answer, signed_in


@pytest.mark.parametrize("provider", ["google", "microsoft"])
def test_start_goes_to_the_provider(client, ready, provider):
    answer = client.get(f"/api/auth/oauth/{provider}/start", follow_redirects=False)
    target = urlparse(answer.headers["location"])
    assert target.netloc in ("accounts.google.com", "login.microsoftonline.com")
    assert parse_qs(target.query)["redirect_uri"] == [
        f"https://crm.example/api/auth/oauth/{provider}/callback"
    ]


@pytest.mark.parametrize("provider", ["google", "microsoft"])
def test_not_configured_returns_to_login(client, monkeypatch, provider):
    monkeypatch.setattr(oauth.settings, f"{provider}_client_id", "")
    answer = client.get(f"/api/auth/oauth/{provider}/start", follow_redirects=False)
    assert answer.headers["location"].endswith("/login?oauth=unavailable")


@pytest.mark.parametrize("provider", ["google", "microsoft"])
def test_cancelled_or_forged_returns_to_login(client, ready, provider):
    for query in ("error=access_denied&state=s", "code=c&state=forged"):
        answer = client.get(f"/api/auth/oauth/{provider}/callback?{query}", follow_redirects=False)
        assert answer.headers["location"].endswith("/login?oauth=failed")


@pytest.mark.parametrize(
    ("provider", "claims", "email"),
    [
        ("google", {"email": "Ana@Example.com", "email_verified": True}, "ana@example.com"),
        ("google", {"email": "ana@example.com", "email_verified": False}, ""),
        ("google", {"email": "ana@example.com", "email_verified": True, "aud": "other"}, ""),
        ("microsoft", {"email": "Ana@Example.com"}, "ana@example.com"),
        ("microsoft", {"email": "ana@example.com", "xms_edov": True}, "ana@example.com"),
        ("microsoft", {"email": "ana@example.com", "xms_edov": False}, ""),
        ("microsoft", {"preferred_username": "ana@example.com", "upn": "ana@example.com"}, ""),
        ("microsoft", {"email": "ana@example.com", "aud": "other"}, ""),
    ],
)
def test_only_a_verified_address_counts(client, ready, monkeypatch, provider, claims, email):
    _, signed_in = _callback(client, monkeypatch, provider, claims)
    assert signed_in == [email]


@pytest.mark.parametrize("provider", ["google", "microsoft"])
def test_refused_code_returns_to_login(client, ready, monkeypatch, provider):
    answer, signed_in = _callback(client, monkeypatch, provider, {}, status=400)
    assert signed_in == []
    assert answer.headers["location"].endswith("/login?oauth=failed")
