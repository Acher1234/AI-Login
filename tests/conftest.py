import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from ai_login.config import Settings, get_settings
from ai_login.main import create_app


@pytest.fixture(autouse=True)
def default_settings(monkeypatch: pytest.MonkeyPatch) -> Generator[None]:
    """Run every test on the default settings, whatever the local environment and `.env` contain."""
    monkeypatch.setattr(Settings, "model_config", {**Settings.model_config, "env_file": None})
    for name in list(os.environ):
        if name.upper().startswith("AI_LOGIN_") or name.upper() == "LOGS_BODY":
            monkeypatch.delenv(name)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client() -> Generator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client
