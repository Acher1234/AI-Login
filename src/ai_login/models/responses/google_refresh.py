from datetime import datetime

from pydantic import BaseModel


class GoogleRefreshResponse(BaseModel):
    """Same field names as the credentials sent at sign-in."""

    token: str
    expiry: datetime
    scopes: tuple[str, ...]
