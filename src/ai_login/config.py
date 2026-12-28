"""Application settings, read from the environment and `.env`."""

from functools import lru_cache
from typing import Annotated, Any, Literal, Self
from urllib.parse import urlsplit

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from ai_login.const.telemetry import SECRET_FIELDS
from ai_login.models.domain.mode import Mode


def _split(value: Any) -> Any:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


def _check_url(value: str) -> str:
    url = urlsplit(value.strip())
    local = url.hostname in ("localhost", "127.0.0.1", "::1")
    if not url.hostname or not (url.scheme == "https" or (url.scheme == "http" and local)):
        raise ValueError("must be an https:// URL (http:// only for localhost)")
    if url.query or url.fragment or url.username is not None:
        raise ValueError("must not contain a query, a fragment or a user")
    return url.geturl().rstrip("/")


_PublicUrl = Annotated[str, AfterValidator(_check_url)]

# How a list is written in the environment: a,b,c
_CommaSeparated = (NoDecode, BeforeValidator(_split))


class GoogleSettings(BaseModel):
    """The company's Google client, from AI_LOGIN_GOOGLE_*. Enterprise mode only."""

    client_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    client_secret: Annotated[SecretStr, Field(min_length=1)]
    # Short names (gmail) or full scopes.
    scopes: Annotated[tuple[str, ...], *_CommaSeparated, Field(min_length=1)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AI_LOGIN_",
        env_file=".env",
        # AI_LOGIN_GOOGLE_CLIENT_ID -> google.client_id
        env_nested_delimiter="_",
        env_nested_max_split=1,
        extra="ignore",
        frozen=True,
        # Startup errors must not print secrets.
        hide_input_in_errors=True,
    )

    service_name: str = "ai-login"
    host: str = "127.0.0.1"
    port: int = 8080
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    # Base URL of an OTLP/HTTP collector, e.g. http://localhost:4318. Unset = console only.
    otlp_endpoint: str | None = None
    # Log request and response bodies, with every value masked. Read from LOGS_BODY, without the prefix.
    # Always off when otlp_endpoint is set, see `body_logs_enabled`.
    logs_body: Annotated[bool, Field(validation_alias="LOGS_BODY")] = True
    # Fields whose value is shown. Comma-separated dotted paths, e.g. scopes,client_secret.client_id
    log_body_fields: Annotated[frozenset[str], *_CommaSeparated] = frozenset()

    mode: Mode = Mode.RELAY
    # Base of the redirect and WebSocket URLs, as seen by the user's browser and the agents.
    public_url: _PublicUrl = "http://localhost:8080"
    # Relay mode: seconds an agent has to send its OAuth client.
    request_timeout: Annotated[float, Field(gt=0)] = 30.0
    google: GoogleSettings | None = None

    @field_validator("log_body_fields")
    @classmethod
    def _reject_secret_fields(cls, value: frozenset[str]) -> frozenset[str]:
        for path in sorted(value):
            if path.rsplit(".", 1)[-1].lower().replace("_", "").replace("-", "") in SECRET_FIELDS:
                raise ValueError(f"{path} is a secret and cannot be logged")
        return value

    @model_validator(mode="after")
    def _match_mode(self) -> Self:
        if self.mode is Mode.ENTERPRISE and self.google is None:
            raise ValueError("enterprise mode needs AI_LOGIN_GOOGLE_CLIENT_ID, _CLIENT_SECRET and _SCOPES")
        if self.mode is Mode.RELAY and self.google is not None:
            raise ValueError("AI_LOGIN_GOOGLE_* is for enterprise mode only: set AI_LOGIN_MODE=enterprise")
        return self

    @model_validator(mode="after")
    def _keep_bodies_local(self) -> Self:
        if "logs_body" in self.model_fields_set and self.logs_body and self.otlp_endpoint:
            raise ValueError("LOGS_BODY is for local development: unset otlp_endpoint to use it")
        return self

    @property
    def google_callback_url(self) -> str:
        """The redirect URI to register on the Google OAuth client."""
        return f"{self.public_url}/api/google/callback"

    @property
    def body_logs_enabled(self) -> bool:
        """Bodies stay on this machine: never log them when logs are exported."""
        return self.logs_body and not self.otlp_endpoint


@lru_cache
def get_settings() -> Settings:
    return Settings()
