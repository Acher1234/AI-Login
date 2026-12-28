class AppError(Exception):
    """An error whose message can be shown to agents and users. Never put a secret in it."""

    status_code = 500

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)
