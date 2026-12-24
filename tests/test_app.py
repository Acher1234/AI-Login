from __future__ import annotations

import time
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from ai_login.app import create_app
from ai_login.config import ConfigError, Settings

GOOGLE_ID = "123-abc.apps.googleusercontent.com"
WEB_CLIENT = {"web": {"client_id": GOOGLE_ID, "client_secret": "bot-secret"}}
DRIVE = "https://www.googleapis.com/auth/drive"


def fake_token_endpoint(request: httpx.Request) -> httpx.Response:
    form = parse_qs(request.content.decode())
    grant = form["grant_type"][0]
    if grant == "authorization_code" and form["code"][0] == "good" and form.get("code_verifier"):
        return httpx.Response(
            200,
            json={
                "access_token": "at-1",
                "expires_in": 3599,
                "refresh_token": "rt-1",
                "scope": form.get("scope", [DRIVE])[0],
            },
        )
    if grant == "refresh_token" and form["refresh_token"][0] == "rt-1" and form["client_secret"][0] == "srv-secret":
        return httpx.Response(200, json={"access_token": "at-2", "expires_in": 3599})
    return httpx.Response(400, json={"error": "invalid_grant"})


def client_for(**env: str) -> TestClient:
    settings = Settings.from_env({"AI_LOGIN_PUBLIC_URL": "https://login.example.com", **env})
    return TestClient(create_app(settings, transport=httpx.MockTransport(fake_token_endpoint)))


ENTERPRISE = {
    "GOOGLE_CLIENT_ID": "srv.apps.googleusercontent.com",
    "GOOGLE_CLIENT_SECRET": "srv-secret",
    "GOOGLE_SCOPES": "gmail,calendar",
    "AI_LOGIN_API_KEYS": "key-a,key-b",
}


def start(client: TestClient, body: dict, key: str | None = None) -> dict:
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    resp = client.post("/google/sessions", json=body, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def finish(client: TestClient, session: dict, code: str = "good") -> dict:
    state = parse_qs(urlparse(session["auth_url"]).query)["state"][0]
    assert client.get("/google/callback", params={"state": state, "code": code}).status_code in (200, 400)
    with client.websocket_connect(f"/sessions/{session['id']}/ws?token={session['ws_token']}") as ws:
        return ws.receive_json()


def test_health_lists_providers_and_modes() -> None:
    with client_for() as c:
        body = c.get("/health").json()
    assert body["providers"]["google"] == {"mode": "relay", "redirect_uri": "https://login.example.com/google/callback"}


def test_relay_flow_returns_authorized_user() -> None:
    with client_for() as c:
        session = start(c, {"scopes": ["drive"], "client_secret": WEB_CLIENT})
        query = parse_qs(urlparse(session["auth_url"]).query)
        assert query["code_challenge_method"] == ["S256"] and query["access_type"] == ["offline"]
        assert query["scope"] == [DRIVE]
        assert session["ws_url"].startswith("wss://login.example.com/sessions/")
        result = finish(c, session)
        assert result["status"] == "done" and result["mode"] == "relay"
        creds = result["credentials"]
        assert creds["type"] == "authorized_user" and creds["client_secret"] == "bot-secret"
        assert creds["refresh_token"] == "rt-1"
        # single use: the session is gone once delivered
        state = query["state"][0]
        assert c.get("/google/callback", params={"state": state, "code": "good"}).status_code == 400


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        (
            {"scopes": ["drive"], "client_secret": {"installed": {"client_id": GOOGLE_ID, "client_secret": "x"}}},
            "Desktop OAuth clients",
        ),
        ({"scopes": ["https://evil.example/x"], "client_secret": WEB_CLIENT}, "unsupported google scope"),
        ({"client_secret": WEB_CLIENT}, "send the scopes"),
        ({"scopes": ["drive"]}, "send your OAuth client"),
    ],
)
def test_relay_rejects_bad_requests(body: dict, detail: str) -> None:
    with client_for() as c:
        resp = c.post("/google/sessions", json=body)
    assert resp.status_code == 400 and detail in resp.json()["detail"]


def test_enterprise_uses_company_scopes_and_hides_secret() -> None:
    with client_for(**ENTERPRISE) as c:
        assert c.post("/google/sessions", json={}).status_code == 401
        assert (
            c.post("/google/sessions", json={"scopes": [DRIVE]}, headers={"Authorization": "Bearer key-a"}).status_code
            == 400
        )
        session = start(c, {}, key="key-b")
        scope = parse_qs(urlparse(session["auth_url"]).query)["scope"][0].split()
        assert "https://www.googleapis.com/auth/calendar" in scope and DRIVE not in scope
        creds = finish(c, session)["credentials"]
        assert creds["type"] == "ai_login" and "client_secret" not in creds
        assert creds["server"] == "https://login.example.com"
        refreshed = c.post("/google/refresh", json={"refresh_token": "rt-1"}, headers={"Authorization": "Bearer key-a"})
        assert refreshed.status_code == 200 and refreshed.json()["access_token"] == "at-2"


def test_refresh_only_in_enterprise() -> None:
    with client_for() as c:
        assert c.post("/google/refresh", json={"refresh_token": "rt-1"}).status_code == 404


def test_failed_exchange_is_reported() -> None:
    with client_for() as c:
        result = finish(c, start(c, {"scopes": ["drive"], "client_secret": WEB_CLIENT}), code="bad")
    assert result["status"] == "error" and "invalid_grant" in result["error"]


def test_websocket_rejects_bad_token_and_expires() -> None:
    with client_for(AI_LOGIN_SESSION_TTL="1") as c:
        session = start(c, {"scopes": ["drive"], "client_secret": WEB_CLIENT})
        with c.websocket_connect(f"/sessions/{session['id']}/ws?token=wrong") as ws:
            assert ws.receive_json()["status"] == "error"
        time.sleep(0.2)
        with c.websocket_connect(f"/sessions/{session['id']}/ws?token={session['ws_token']}") as ws:
            assert ws.receive_json()["status"] == "expired"


def test_unknown_provider() -> None:
    with client_for() as c:
        assert c.post("/nope/sessions", json={}).status_code == 404


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({}, "AI_LOGIN_PUBLIC_URL"),
        ({"AI_LOGIN_PUBLIC_URL": "https://x", "GOOGLE_CLIENT_ID": "a"}, "set both"),
        ({"AI_LOGIN_PUBLIC_URL": "https://x", "GOOGLE_CLIENT_ID": "a", "GOOGLE_CLIENT_SECRET": "b"}, "GOOGLE_SCOPES"),
        (
            {
                "AI_LOGIN_PUBLIC_URL": "https://x",
                "GOOGLE_CLIENT_ID": "a",
                "GOOGLE_CLIENT_SECRET": "b",
                "GOOGLE_SCOPES": "gmail,foo",
            },
            "unsupported google scope",
        ),
        ({"AI_LOGIN_PUBLIC_URL": "https://x", "AI_LOGIN_PROVIDERS": "google,nope"}, "unknown provider"),
    ],
)
def test_config_errors(env: dict[str, str], message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        Settings.from_env(env)
