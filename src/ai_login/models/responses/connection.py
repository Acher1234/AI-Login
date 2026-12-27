"""Messages sent on the connection WebSocket, in this order: connected, auth_url, then done or error."""

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel

from ai_login.models.domain.mode import Mode
from ai_login.models.domain.sign_in import Credentials


class ConnectedMessage(BaseModel):
    status: Literal["connected"] = "connected"
    id: str
    mode: Mode


class AuthUrlMessage(BaseModel):
    status: Literal["auth_url"] = "auth_url"
    id: str
    auth_url: str
    expires_in: int


class CredentialsResponse(BaseModel):
    # `authorized_user` is the format google-auth reads directly. It needs a client secret.
    type: Literal["authorized_user", "ai_login"]
    client_id: str
    client_secret: str | None
    refresh_token: str | None
    token: str
    expiry: datetime
    scopes: tuple[str, ...]
    token_uri: str

    @classmethod
    def from_domain(cls, credentials: Credentials) -> Self:
        tokens, secret = credentials.tokens, credentials.client_secret
        return cls(
            type="authorized_user" if secret else "ai_login",
            client_id=credentials.client_id,
            client_secret=secret.get_secret_value() if secret else None,
            refresh_token=tokens.refresh_token.get_secret_value() if tokens.refresh_token else None,
            token=tokens.access_token.get_secret_value(),
            expiry=tokens.expiry,
            scopes=tokens.scopes,
            token_uri=tokens.token_uri,
        )


class DoneMessage(BaseModel):
    status: Literal["done"] = "done"
    id: str
    provider: Literal["google"] = "google"
    mode: Mode
    credentials: CredentialsResponse


class ErrorMessage(BaseModel):
    status: Literal["error"] = "error"
    id: str
    error: str
