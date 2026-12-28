from ai_login.models.errors.base import AppError


class SignInFailedError(AppError):
    """The user refused, or the provider returned an error."""

    status_code = 502
