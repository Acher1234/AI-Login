"""Application settings, read from the environment and `.env`."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AI_LOGIN_", env_file=".env", extra="ignore", frozen=True)

    service_name: str = "ai-login"
    host: str = "127.0.0.1"
    port: int = 8080
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    # Base URL of an OTLP/HTTP collector, e.g. http://localhost:4318. Unset = console only.
    otlp_endpoint: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
