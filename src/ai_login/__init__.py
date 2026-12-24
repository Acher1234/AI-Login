"""AI-Login — OAuth sign-in relay for AI agents."""

from __future__ import annotations

import os


def main() -> None:
    """`ai-login` entry point: serve the app (one worker — sessions live in memory)."""
    import uvicorn

    uvicorn.run(
        "ai_login.app:create_app",
        factory=True,
        host=os.environ.get("AI_LOGIN_HOST", "0.0.0.0"),  # noqa: S104 — container default
        port=int(os.environ.get("AI_LOGIN_PORT", "8080")),
        workers=1,
        access_log=False,  # URLs carry OAuth codes and WebSocket tokens
        proxy_headers=True,
    )
