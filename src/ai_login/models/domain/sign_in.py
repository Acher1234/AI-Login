import base64
import hashlib
import secrets
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints


class OAuthClient(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)

    client_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    client_secret: Annotated[SecretStr, Field(min_length=1)]


class SignInRequest(BaseModel):
    """What an agent sends in relay mode."""

    model_config = ConfigDict(frozen=True)

    client: OAuthClient
    scopes: tuple[str, ...]


class SignInSession(BaseModel):
    """A sign-in waiting for the user. `id` is the OAuth `state`: the user can see it."""

    model_config = ConfigDict(frozen=True)

    id: str
    client: OAuthClient
    scopes: tuple[str, ...]
    code_verifier: SecretStr = Field(default_factory=lambda: SecretStr(secrets.token_urlsafe(64)))

    @property
    def code_challenge(self) -> str:
        digest = hashlib.sha256(self.code_verifier.get_secret_value().encode()).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


class StartedSignIn(BaseModel):
    auth_url: str
    expires_in: int


class Tokens(BaseModel):
    model_config = ConfigDict(frozen=True)

    access_token: SecretStr
    refresh_token: SecretStr | None
    expiry: datetime
    scopes: tuple[str, ...]
    token_uri: str


class Credentials(BaseModel):
    model_config = ConfigDict(frozen=True)

    client_id: str
    # None in enterprise mode: agents never see the company's secret.
    client_secret: SecretStr | None
    tokens: Tokens


class SignInResult(BaseModel):
    """Either `credentials` or `error`."""

    model_config = ConfigDict(frozen=True)

    credentials: Credentials | None = None
    error: str | None = None
