class AppError(Exception):
    """An error whose message can be shown to agents and users. Never put a secret in it."""

    status_code = 500

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class InvalidRequestError(AppError):
    status_code = 400


class InvalidApiKeyError(AppError):
    status_code = 401


class LinkExpiredError(AppError):
    """Sign-in unknown, already used, or not finished in time."""

    status_code = 408


class SignInFailedError(AppError):
    """The user refused, or the provider returned an error."""

    status_code = 502


class TooManySignInsError(AppError):
    status_code = 503
