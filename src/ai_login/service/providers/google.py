import re
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ConfigDict, SecretStr, ValidationError

from ai_login.models.domain.sign_in import OAuthClient, SignInSession, Tokens
from ai_login.service.errors import InvalidRequestError, SignInFailedError


class _TokenResponse(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    access_token: SecretStr
    refresh_token: SecretStr | None = None
    expires_in: int = 3600
    scope: str | None = None


class _ErrorResponse(BaseModel):
    error: str


class GoogleProvider:
    AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105  an address, not a secret

    _PREFIX = "https://www.googleapis.com/auth/"
    _OTHER_SCOPES = frozenset({"openid", "email", "profile", "https://mail.google.com/"})
    _FULL_SCOPE = re.compile(re.escape(_PREFIX) + r"[a-z0-9._-]+")
    # Short names -> scopes, without the prefix.
    _SERVICES: dict[str, tuple[str, ...]] = {  # noqa: RUF012  never modified
        "gmail": ("gmail.modify", "gmail.settings.basic"),
        "calendar": ("calendar",),
        "drive": ("drive",),
        "sheets": ("spreadsheets",),
        "docs": ("documents",),
        "slides": ("presentations",),
        "tasks": ("tasks",),
        "people": ("contacts", "directory.readonly"),
        "chat": ("chat.spaces", "chat.messages", "chat.memberships"),
        "forms": ("forms.body", "forms.responses.readonly"),
        "keep": ("keep",),
        "meet": ("meetings.space.created", "meetings.space.readonly"),
        "classroom": (
            "classroom.courses",
            "classroom.rosters",
            "classroom.coursework.students",
            "classroom.announcements",
            "classroom.topics",
        ),
        "script": ("script.projects", "script.deployments"),
        "events": ("chat.messages.readonly", "pubsub"),
        "admin-reports": ("admin.reports.audit.readonly", "admin.reports.usage.readonly"),
        "modelarmor": ("cloud-platform",),
        "workflow": ("calendar", "tasks", "gmail.modify", "drive", "chat.messages"),
    }

    def __init__(self, http: httpx.AsyncClient, redirect_uri: str) -> None:
        self._http = http
        self._redirect_uri = redirect_uri

    @staticmethod
    def check_client(client: OAuthClient) -> None:
        if not client.client_id.endswith(".apps.googleusercontent.com"):
            raise InvalidRequestError("client_id is not a Google OAuth client id")

    @classmethod
    def expand_scopes(cls, names: Iterable[str]) -> tuple[str, ...]:
        """Turn short names and full scopes into sorted, unique full scopes."""
        scopes: set[str] = set()
        for name in names:
            if name in cls._SERVICES:
                scopes.update(cls._PREFIX + scope for scope in cls._SERVICES[name])
            elif name in cls._OTHER_SCOPES or cls._FULL_SCOPE.fullmatch(name):
                scopes.add(name)
            else:
                raise InvalidRequestError(f"Unsupported Google scope: {name}")
        return tuple(sorted(scopes))

    def auth_url(self, session: SignInSession) -> str:
        params = {
            "client_id": session.client.client_id,
            "redirect_uri": self._redirect_uri,
            "response_type": "code",
            "scope": " ".join(session.scopes),
            "state": session.id,
            "code_challenge": session.code_challenge,
            "code_challenge_method": "S256",
            # Both are needed to always get a refresh token.
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{self.AUTHORIZE_URL}?{urlencode(params)}"

    async def exchange_code(self, session: SignInSession, code: str) -> Tokens:
        data = {
            "client_id": session.client.client_id,
            "client_secret": session.client.client_secret.get_secret_value(),
            "code": code,
            "code_verifier": session.code_verifier.get_secret_value(),
            "grant_type": "authorization_code",
            "redirect_uri": self._redirect_uri,
        }
        try:
            response = await self._http.post(self.TOKEN_URL, data=data)
        except httpx.HTTPError:
            raise SignInFailedError("Google could not be reached") from None
        if response.status_code != 200:
            raise SignInFailedError(f"Google refused the sign-in: {self._error_code(response)}")
        try:
            token = _TokenResponse.model_validate_json(response.content)
        except ValidationError:
            raise SignInFailedError("Google sent an unexpected answer") from None
        return Tokens(
            access_token=token.access_token,
            refresh_token=token.refresh_token,
            expiry=datetime.now(UTC) + timedelta(seconds=token.expires_in),
            # The user may grant only some of the requested scopes.
            scopes=session.scopes if token.scope is None else tuple(token.scope.split()),
            token_uri=self.TOKEN_URL,
        )

    @staticmethod
    def _error_code(response: httpx.Response) -> str:
        try:
            return _ErrorResponse.model_validate_json(response.content).error
        except ValidationError:
            return f"HTTP {response.status_code}"
