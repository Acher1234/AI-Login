"""Settings from the environment. Per provider, enterprise mode = <NAME>_CLIENT_ID + _SECRET set."""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass

from ai_login.providers import PROVIDERS, OAuthProvider, ProviderError

log = logging.getLogger("ai_login")


class ConfigError(RuntimeError):
    """Invalid server configuration (raised at startup)."""


@dataclass(frozen=True)
class ProviderConfig:
    provider: OAuthProvider
    client_id: str = ""
    client_secret: str = ""
    scopes: tuple[str, ...] = ()  # enterprise only: fixed by the company

    @property
    def mode(self) -> str:
        return "enterprise" if self.client_id and self.client_secret else "relay"


@dataclass(frozen=True)
class Settings:
    public_url: str
    providers: dict[str, ProviderConfig]
    api_keys: frozenset[str] = frozenset()
    session_ttl: int = 600
    max_sessions: int = 1000

    def redirect_uri(self, provider: str) -> str:
        return f"{self.public_url}/{provider}/callback"

    @property
    def ws_base(self) -> str:
        scheme, rest = self.public_url.split("://", 1)
        return ("wss" if scheme == "https" else "ws") + "://" + rest

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env
        public_url = env.get("AI_LOGIN_PUBLIC_URL", "").strip().rstrip("/")
        if not public_url.startswith(("https://", "http://")):
            raise ConfigError("AI_LOGIN_PUBLIC_URL is required (e.g. https://login.example.com)")
        enabled = [p.strip() for p in env.get("AI_LOGIN_PROVIDERS", ",".join(PROVIDERS)).split(",") if p.strip()]
        api_keys = frozenset(k.strip() for k in env.get("AI_LOGIN_API_KEYS", "").split(",") if k.strip())
        configs: dict[str, ProviderConfig] = {}
        for name in enabled:
            if name not in PROVIDERS:
                raise ConfigError(f"AI_LOGIN_PROVIDERS: unknown provider {name!r}; known: {', '.join(PROVIDERS)}")
            configs[name] = _provider_config(PROVIDERS[name], env)
            if configs[name].mode == "enterprise" and not api_keys:
                log.warning("%s enterprise mode without AI_LOGIN_API_KEYS: anyone can use the client", name)
        return cls(
            public_url=public_url,
            providers=configs,
            api_keys=api_keys,
            session_ttl=int(env.get("AI_LOGIN_SESSION_TTL", "600")),
            max_sessions=int(env.get("AI_LOGIN_MAX_SESSIONS", "1000")),
        )


def _provider_config(provider: OAuthProvider, env: Mapping[str, str]) -> ProviderConfig:
    prefix = provider.name.upper()
    cid = env.get(f"{prefix}_CLIENT_ID", "").strip()
    secret = env.get(f"{prefix}_CLIENT_SECRET", "").strip()
    if bool(cid) != bool(secret):
        raise ConfigError(f"set both {prefix}_CLIENT_ID and {prefix}_CLIENT_SECRET (enterprise) or neither (relay)")
    if not cid:
        return ProviderConfig(provider)
    raw = [s.strip() for s in env.get(f"{prefix}_SCOPES", "").split(",") if s.strip()]
    if not raw:
        raise ConfigError(f"{provider.name} enterprise mode needs {prefix}_SCOPES (e.g. gmail,calendar,drive)")
    try:
        scopes = provider.expand_scopes(raw)
    except ProviderError as exc:
        raise ConfigError(f"{prefix}_SCOPES: {exc}") from exc
    return ProviderConfig(provider, cid, secret, tuple(scopes))
