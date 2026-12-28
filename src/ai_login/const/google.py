import re

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105  an address, not a secret
HTTP_TIMEOUT = 10.0  # seconds

CLIENT_ID_SUFFIX = ".apps.googleusercontent.com"

SCOPE_PREFIX = "https://www.googleapis.com/auth/"
FULL_SCOPE_PATTERN = re.compile(re.escape(SCOPE_PREFIX) + r"[a-z0-9._-]+")
OTHER_SCOPES = frozenset({"openid", "email", "profile", "https://mail.google.com/"})
# Short names -> scopes, without the prefix.
SERVICE_SCOPES: dict[str, tuple[str, ...]] = {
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
