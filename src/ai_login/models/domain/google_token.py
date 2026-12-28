from pydantic import BaseModel, SecretStr


class GoogleTokenResponse(BaseModel):
    """What Google's token endpoint returns."""

    access_token: SecretStr
    refresh_token: SecretStr | None = None
    expires_in: int = 3600
    scope: str | None = None
