"""In-memory, single-use sign-in sessions (run one worker)."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import secrets
import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Session:
    provider: str
    client_id: str
    client_secret: str | None  # relay only, dropped once the code is exchanged
    scopes: list[str]
    expires_at: float
    verifier: str = field(default_factory=lambda: secrets.token_urlsafe(64))
    ws_token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    done: asyncio.Event = field(default_factory=asyncio.Event)
    result: dict[str, Any] | None = None

    @property
    def challenge(self) -> str:
        digest = hashlib.sha256(self.verifier.encode()).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()

    def finish(self, result: dict[str, Any]) -> None:
        self.client_secret = None
        self.result = result
        self.done.set()


class SessionStore:
    def __init__(self, ttl: int, max_sessions: int) -> None:
        self.ttl = ttl
        self.max_sessions = max_sessions
        self._sessions: dict[str, Session] = {}

    def purge(self) -> None:
        now = time.time()
        for sid in [sid for sid, s in self._sessions.items() if s.expires_at < now]:
            del self._sessions[sid]

    def create(
        self, provider: str, client_id: str, client_secret: str | None, scopes: list[str]
    ) -> tuple[str, Session]:
        self.purge()
        if len(self._sessions) >= self.max_sessions:
            raise OverflowError("too many pending sessions")
        sid = secrets.token_urlsafe(18)
        self._sessions[sid] = Session(provider, client_id, client_secret, scopes, time.time() + self.ttl)
        return sid, self._sessions[sid]

    def get(self, sid: str) -> Session | None:
        session = self._sessions.get(sid)
        if session and session.expires_at < time.time():
            del self._sessions[sid]
            return None
        return session

    def drop(self, sid: str) -> None:
        self._sessions.pop(sid, None)
