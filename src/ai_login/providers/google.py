"""Google (Workspace APIs) provider."""

from __future__ import annotations

from typing import Any

from ai_login.providers.base import OAuthProvider, ProviderError

_P = "https://www.googleapis.com/auth/"


def _scopes(*names: str) -> tuple[str, ...]:
    return tuple(_P + n for n in names)


class GoogleProvider(OAuthProvider):
    def parse_client(self, payload: dict[str, Any] | None, redirect_uri: str) -> tuple[str, str]:
        if payload and "installed" in payload:
            raise ProviderError(
                "Desktop OAuth clients only accept localhost redirects: use a Web application client "
                f"with redirect URI {redirect_uri}"
            )
        cid, secret = super().parse_client((payload or {}).get("web", payload), redirect_uri)
        if not cid.endswith(".apps.googleusercontent.com"):
            raise ProviderError("not a Google OAuth client id")
        return cid, secret

    def relay_credentials(self, client_id: str, client_secret: str, token: dict[str, Any]) -> dict[str, Any]:
        # `authorized_user` is the format google-auth, gcloud and gws read directly.
        return {"type": "authorized_user", "client_id": client_id, "client_secret": client_secret, **token}


GOOGLE = GoogleProvider(
    name="google",
    authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
    token_url="https://oauth2.googleapis.com/token",  # noqa: S106 — endpoint URL, not a secret
    scope_prefixes=(_P, "https://mail.google.com/"),
    open_scopes=frozenset({"openid", "email", "profile"}),
    service_scopes={
        "gmail": _scopes("gmail.modify", "gmail.settings.basic"),
        "calendar": _scopes("calendar"),
        "drive": _scopes("drive"),
        "sheets": _scopes("spreadsheets"),
        "docs": _scopes("documents"),
        "slides": _scopes("presentations"),
        "tasks": _scopes("tasks"),
        "people": _scopes("contacts", "directory.readonly"),
        "chat": _scopes("chat.spaces", "chat.messages", "chat.memberships"),
        "forms": _scopes("forms.body", "forms.responses.readonly"),
        "keep": _scopes("keep"),
        "meet": _scopes("meetings.space.created", "meetings.space.readonly"),
        "classroom": _scopes(
            "classroom.courses",
            "classroom.rosters",
            "classroom.coursework.students",
            "classroom.announcements",
            "classroom.topics",
        ),
        "script": _scopes("script.projects", "script.deployments"),
        "events": _scopes("chat.messages.readonly", "pubsub"),
        "admin-reports": _scopes("admin.reports.audit.readonly", "admin.reports.usage.readonly"),
        "modelarmor": _scopes("cloud-platform"),
        "workflow": _scopes("calendar", "tasks", "gmail.modify", "drive", "chat.messages"),
    },
    # offline + consent: always get a refresh token
    extra_authorize_params={"access_type": "offline", "prompt": "consent", "include_granted_scopes": "true"},
)
