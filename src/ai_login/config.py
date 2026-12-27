"""Application settings, read from the environment and `.env`."""

from functools import lru_cache
from typing import Annotated, Any, Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Values that are never logged, whatever the settings say. Compared without case, `_` and `-`.
_SECRET_FIELDS = frozenset(
    {
        "accesstoken",
        "apikey",
        "authorization",
        "clientsecret",
        "code",
        "codeverifier",
        "idtoken",
        "password",
        "refreshtoken",
        "token",
        "wstoken",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AI_LOGIN_", env_file=".env", extra="ignore", frozen=True)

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
    log_body_fields: Annotated[frozenset[str], NoDecode] = frozenset()

    @field_validator("log_body_fields", mode="before")
    @classmethod
    def _split_fields(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [name.strip() for name in value.split(",") if name.strip()]
        return value

    @field_validator("log_body_fields")
    @classmethod
    def _reject_secret_fields(cls, value: frozenset[str]) -> frozenset[str]:
        for path in sorted(value):
            if path.rsplit(".", 1)[-1].lower().replace("_", "").replace("-", "") in _SECRET_FIELDS:
                raise ValueError(f"{path} is a secret and cannot be logged")
        return value

    @model_validator(mode="after")
    def _keep_bodies_local(self) -> Self:
        if "logs_body" in self.model_fields_set and self.logs_body and self.otlp_endpoint:
            raise ValueError("LOGS_BODY is for local development: unset otlp_endpoint to use it")
        return self

    @property
    def body_logs_enabled(self) -> bool:
        """Bodies stay on this machine: never log them when logs are exported."""
        return self.logs_body and not self.otlp_endpoint


@lru_cache
def get_settings() -> Settings:
    return Settings()
