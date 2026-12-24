"""AI-Login: OAuth sign-in relay for AI agents that cannot receive a localhost redirect.

Flow: POST /{provider}/sessions → {id, auth_url, ws_url, ws_token} · bot waits on WS /sessions/{id}/ws
· user opens auth_url → provider → GET /{provider}/callback → credentials pushed on the WebSocket
→ session deleted. Per provider: enterprise mode (client + scopes held by the server, bots refresh
through POST /{provider}/refresh) or relay mode (bots send their own client and scopes).
"""

from __future__ import annotations

import asyncio
import secrets
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import FastAPI, Header, HTTPException, Query, Request, WebSocket
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from ai_login.config import ProviderConfig, Settings
from ai_login.pages import page
from ai_login.providers import ProviderError
from ai_login.sessions import SessionStore


class SessionRequest(BaseModel):
    scopes: list[str] | None = Field(default=None, max_length=50)  # relay only
    client_secret: dict[str, Any] | None = None  # relay only: the bot's OAuth client


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=4096)


def _expiry(expires_in: int) -> str:
    return (datetime.now(UTC) + timedelta(seconds=int(expires_in))).isoformat()


def create_app(settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    """App factory (uvicorn --factory). `transport` lets tests fake the providers' token endpoints."""
    settings = settings or Settings.from_env()
    store = SessionStore(settings.session_ttl, settings.max_sessions)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        async with httpx.AsyncClient(timeout=20, transport=transport) as client:
            app.state.http = client
            yield

    app = FastAPI(title="AI-Login", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def provider_config(name: str) -> ProviderConfig:
        if name not in settings.providers:
            raise HTTPException(404, f"unknown provider {name!r}")
        return settings.providers[name]

    def check_api_key(authorization: str | None) -> None:
        if not settings.api_keys:
            return
        token = (authorization or "").removeprefix("Bearer ").strip()
        if not any(secrets.compare_digest(token, key) for key in settings.api_keys):
            raise HTTPException(401, "invalid or missing API key")

    async def token_request(request: Request, url: str, data: dict[str, str]) -> dict[str, Any]:
        resp = await request.app.state.http.post(url, data=data, headers={"Accept": "application/json"})
        body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        if resp.status_code != 200:
            detail = f"{body.get('error', resp.status_code)} {body.get('error_description', '')}".strip()
            raise HTTPException(502, f"token endpoint: {detail}")
        return body

    @app.get("/health")
    async def health() -> dict[str, Any]:
        providers: dict[str, Any] = {}
        for name, cfg in settings.providers.items():
            info: dict[str, Any] = {"mode": cfg.mode, "redirect_uri": settings.redirect_uri(name)}
            if cfg.mode == "enterprise":
                info["scopes"] = list(cfg.scopes)
            providers[name] = info
        return {"status": "ok", "api_key_required": bool(settings.api_keys), "providers": providers}

    @app.post("/{provider}/sessions")
    async def create_session(
        provider: str, req: SessionRequest, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        cfg = provider_config(provider)
        check_api_key(authorization)
        redirect_uri = settings.redirect_uri(provider)
        try:
            if cfg.mode == "enterprise":
                if req.scopes or req.client_secret:
                    raise ProviderError("enterprise mode: scopes and OAuth client are set by the server, send neither")
                cid, csecret, scopes = cfg.client_id, None, list(cfg.scopes)
            else:
                if not req.scopes:
                    raise ProviderError("relay mode: send the scopes to request")
                cid, csecret = cfg.provider.parse_client(req.client_secret, redirect_uri)
                scopes = cfg.provider.expand_scopes(req.scopes)
            sid, session = store.create(provider, cid, csecret, scopes)
        except ProviderError as exc:
            raise HTTPException(400, str(exc)) from exc
        except OverflowError as exc:
            raise HTTPException(503, f"{exc}, retry later") from exc
        params = {
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(scopes),
            "state": sid,
            "code_challenge": session.challenge,
            "code_challenge_method": "S256",
            **cfg.provider.extra_authorize_params,
        }
        return {
            "id": sid,
            "provider": provider,
            "mode": cfg.mode,
            "auth_url": f"{cfg.provider.authorize_url}?{urlencode(params)}",
            "ws_url": f"{settings.ws_base}/sessions/{sid}/ws",
            "ws_token": session.ws_token,
            "expires_in": settings.session_ttl,
        }

    @app.get("/{provider}/callback", response_class=HTMLResponse)
    async def callback(
        request: Request, provider: str, state: str = "", code: str = "", error: str = ""
    ) -> HTMLResponse:
        cfg = provider_config(provider)
        session = store.get(state)
        if not session or session.provider != provider:
            return page("Link expired", "This sign-in link is no longer valid. Ask the bot for a new one.", ok=False)
        if session.done.is_set():
            return page("Already done", "This sign-in was already completed. You can close this tab.", ok=True)
        if error or not code:
            session.finish({"status": "error", "error": error or "missing code"})
            return page("Sign-in cancelled", f"The provider returned: {error or 'no code'}.", ok=False)
        secret = session.client_secret or cfg.client_secret
        try:
            token = await token_request(
                request,
                cfg.provider.token_url,
                {
                    "client_id": session.client_id,
                    "client_secret": secret,
                    "code": code,
                    "code_verifier": session.verifier,
                    "grant_type": "authorization_code",
                    "redirect_uri": settings.redirect_uri(provider),
                },
            )
        except HTTPException as exc:
            session.finish({"status": "error", "error": exc.detail})
            return page("Sign-in failed", str(exc.detail), ok=False)
        creds = {
            "refresh_token": token.get("refresh_token", ""),
            "token": token.get("access_token", ""),
            "expiry": _expiry(token.get("expires_in", 3600)),
            "scopes": str(token.get("scope", " ".join(session.scopes))).split(),
            "token_uri": cfg.provider.token_url,
        }
        if cfg.mode == "relay":
            creds = cfg.provider.relay_credentials(session.client_id, secret, creds)
        else:
            creds = {
                "type": "ai_login",
                "provider": provider,
                "server": settings.public_url,
                "client_id": session.client_id,
                **creds,
            }
        session.finish({"status": "done", "provider": provider, "mode": cfg.mode, "credentials": creds})
        return page("Signed in", "Access granted. You can close this tab and go back to the bot.", ok=True)

    @app.websocket("/sessions/{sid}/ws")
    async def wait_session(ws: WebSocket, sid: str, token: str = Query(default="")) -> None:
        await ws.accept()
        session = store.get(sid)
        if not session or not secrets.compare_digest(token, session.ws_token):
            await ws.send_json({"status": "error", "error": "unknown session or bad token"})
            await ws.close(code=4401)
            return
        try:
            await asyncio.wait_for(session.done.wait(), timeout=max(0.1, session.expires_at - time.time()))
            await ws.send_json(session.result)
        except TimeoutError:
            await ws.send_json({"status": "expired", "error": "user did not finish sign-in in time"})
        store.drop(sid)  # delivered or expired: forget everything
        await ws.close()

    @app.post("/{provider}/refresh")
    async def refresh(
        request: Request, provider: str, req: RefreshRequest, authorization: str | None = Header(default=None)
    ) -> dict[str, Any]:
        cfg = provider_config(provider)
        if cfg.mode != "enterprise":
            raise HTTPException(404, "refresh is only available in enterprise mode")
        check_api_key(authorization)
        token = await token_request(
            request,
            cfg.provider.token_url,
            {
                "client_id": cfg.client_id,
                "client_secret": cfg.client_secret,
                "refresh_token": req.refresh_token,
                "grant_type": "refresh_token",
            },
        )
        expires_in = token.get("expires_in", 3600)
        return {
            "access_token": token["access_token"],
            "expires_in": expires_in,
            "expiry": _expiry(expires_in),
            "scope": token.get("scope", ""),
        }

    return app
