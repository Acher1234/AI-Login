"""Registry of supported OAuth providers. Add a provider: new module + one entry here."""

from __future__ import annotations

from ai_login.providers.base import OAuthProvider, ProviderError
from ai_login.providers.google import GOOGLE

PROVIDERS: dict[str, OAuthProvider] = {p.name: p for p in (GOOGLE,)}

__all__ = ["PROVIDERS", "OAuthProvider", "ProviderError"]
