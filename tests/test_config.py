import pytest
from pydantic import ValidationError

from ai_login.config import Settings
from ai_login.models.domain.mode import Mode

GOOGLE = {
    "AI_LOGIN_GOOGLE_CLIENT_ID": "company.apps.googleusercontent.com",
    "AI_LOGIN_GOOGLE_CLIENT_SECRET": "hidden-value",
    "AI_LOGIN_GOOGLE_SCOPES": "gmail, calendar",
}
ENTERPRISE = {"AI_LOGIN_MODE": "enterprise", **GOOGLE}


class TestSettings:
    @staticmethod
    def load(monkeypatch: pytest.MonkeyPatch, env: dict[str, str]) -> Settings:
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        return Settings()

    def test_defaults_to_relay(self) -> None:
        settings = Settings()
        assert settings.mode is Mode.RELAY
        assert settings.google is None

    def test_enterprise(self, monkeypatch: pytest.MonkeyPatch) -> None:
        settings = self.load(monkeypatch, {**ENTERPRISE, "AI_LOGIN_API_KEYS": "a, b"})
        assert settings.mode is Mode.ENTERPRISE
        assert settings.google is not None
        assert settings.google.client_id == "company.apps.googleusercontent.com"
        assert settings.google.client_secret.get_secret_value() == "hidden-value"
        assert settings.google.scopes == ("gmail", "calendar")
        assert {key.get_secret_value() for key in settings.api_keys} == {"a", "b"}
        assert "hidden-value" not in repr(settings)

    @pytest.mark.parametrize(
        ("env", "message"),
        [
            ({"AI_LOGIN_MODE": "other"}, "mode"),
            ({"AI_LOGIN_MODE": "enterprise"}, "enterprise mode needs"),
            ({**ENTERPRISE, "AI_LOGIN_GOOGLE_CLIENT_SECRET": ""}, "google.client_secret"),
            ({**ENTERPRISE, "AI_LOGIN_GOOGLE_SCOPES": ""}, "google.scopes"),
            (GOOGLE, "enterprise mode only"),
            ({"AI_LOGIN_SESSION_TTL": "0"}, "session_ttl"),
            ({"AI_LOGIN_MAX_SESSIONS": "0"}, "max_sessions"),
        ],
    )
    def test_rejects(self, env: dict[str, str], message: str, monkeypatch: pytest.MonkeyPatch) -> None:
        with pytest.raises(ValidationError, match=message) as error:
            self.load(monkeypatch, env)
        assert "hidden-value" not in str(error.value)

    def test_google_callback_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        env = {**ENTERPRISE, "AI_LOGIN_PUBLIC_URL": "https://login.example.com/"}
        assert self.load(monkeypatch, env).google_callback_url == "https://login.example.com/api/google/callback"
        env["AI_LOGIN_GOOGLE_REDIRECT_URL"] = "https://proxy.example.com/google"
        assert self.load(monkeypatch, env).google_callback_url == "https://proxy.example.com/google"

    @pytest.mark.parametrize("url", ["https://login.example.com/", "http://localhost:8080", "http://127.0.0.1:9000"])
    def test_accepts_public_url(self, url: str, monkeypatch: pytest.MonkeyPatch) -> None:
        assert self.load(monkeypatch, {"AI_LOGIN_PUBLIC_URL": url}).public_url == url.rstrip("/")

    @pytest.mark.parametrize("url", ["", "login.example.com", "http://login.example.com", "https://x.com/?a=b"])
    def test_rejects_public_url(self, url: str, monkeypatch: pytest.MonkeyPatch) -> None:
        with pytest.raises(ValidationError, match="public_url"):
            self.load(monkeypatch, {"AI_LOGIN_PUBLIC_URL": url})
