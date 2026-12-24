"""OAuth provider contract: endpoints, scope rules, client parsing and credential shapes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class ProviderError(ValueError):
    """Invalid client or scope for a provider (mapped to HTTP 400)."""


@dataclass(frozen=True)
class OAuthProvider:
    """Authorization-code + PKCE provider. Subclass to change client parsing or credential shapes."""

    name: str
    authorize_url: str
    token_url: str
    scope_prefixes: tuple[str, ...] = ()
    open_scopes: frozenset[str] = frozenset()
    # Short service names admins can use in <PROVIDER>_SCOPES (e.g. "gmail" → full scope URLs).
    service_scopes: dict[str, tuple[str, ...]] = field(default_factory=dict)
    extra_authorize_params: dict[str, str] = field(default_factory=dict)

    def check_scope(self, scope: str) -> str:
        if scope in self.open_scopes or (self.scope_prefixes and scope.startswith(self.scope_prefixes)):
            return scope
        raise ProviderError(f"unsupported {self.name} scope: {scope}")

    def expand_scopes(self, items: list[str]) -> list[str]:
        """Service names and/or full scopes → sorted unique scopes."""
        scopes: set[str] = set()
        for item in items:
            if item in self.service_scopes:
                scopes.update(self.service_scopes[item])
            else:
                scopes.add(self.check_scope(item))
        return sorted(scopes)

    def parse_client(self, payload: dict[str, Any] | None, redirect_uri: str) -> tuple[str, str]:
        """Relay mode: extract (client_id, client_secret) from what the bot sent."""
        if not payload:
            raise ProviderError("relay mode: send your OAuth client as client_secret")
        cid = str(payload.get("client_id", "")).strip()
        secret = str(payload.get("client_secret", "")).strip()
        if not cid or not secret:
            raise ProviderError("client_secret must contain client_id and client_secret")
        return cid, secret

    def relay_credentials(self, client_id: str, client_secret: str, token: dict[str, Any]) -> dict[str, Any]:
        """Credentials handed to a relay-mode bot (it owns the client, so the secret is included)."""
        return {
            "type": "oauth2",
            "provider": self.name,
            "client_id": client_id,
            "client_secret": client_secret,
            **token,
        }
