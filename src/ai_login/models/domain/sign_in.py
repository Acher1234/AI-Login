import base64
import hashlib
import secrets
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, InstanceOf, SecretStr, StringConstraints
from starlette.websockets import WebSocket


class OAuthClient(BaseModel):
    client_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    client_secret: Annotated[SecretStr, Field(min_length=1)]


class SignInRequest(BaseModel):
    """What a provider needs to start a sign-in. Each provider inherits it and adds its own fields."""


class OAuthConnection(BaseModel):
    """An agent waiting for a user to sign in."""

    # Also the id given to the agent. The user can see it in the link.
    state: str
    # Where the credentials are sent.
    socket: InstanceOf[WebSocket]
    client_id: str
    client_secret: SecretStr
    scopes: tuple[str, ...]
    # PKCE: proves to the provider that the code comes back to the server that asked for it.
    code_verifier: SecretStr = Field(default_factory=lambda: SecretStr(secrets.token_urlsafe(64)))

    @property
    def code_challenge(self) -> str:
        digest = hashlib.sha256(self.code_verifier.get_secret_value().encode()).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


class Tokens(BaseModel):
    access_token: SecretStr
    refresh_token: SecretStr | None
    expiry: datetime
    scopes: tuple[str, ...]
    token_uri: str


class Credentials(BaseModel):
    client_id: str
    # None in enterprise mode: agents never see the company's secret.
    client_secret: SecretStr | None
    tokens: Tokens
