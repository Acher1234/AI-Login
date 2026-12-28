from typing import Annotated

from pydantic import BaseModel, Field, SecretStr, StringConstraints


class GoogleConnectionRequest(BaseModel):
    """The message an agent sends in relay mode."""

    client_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    client_secret: Annotated[SecretStr, Field(min_length=1)]
    scopes: Annotated[list[str], Field(min_length=1, max_length=50, description="Short names or full scopes")]
