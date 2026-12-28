from ai_login.models.errors.base import AppError


class InvalidRequestError(AppError):
    status_code = 400
