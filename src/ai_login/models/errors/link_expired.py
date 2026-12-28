from ai_login.models.errors.base import AppError


class LinkExpiredError(AppError):
    """Sign-in unknown, already used, or cancelled because the agent left."""

    status_code = 400
