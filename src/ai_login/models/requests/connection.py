from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints


class ConnectionRequest(BaseModel):
    """The message an agent sends in relay mode."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    client_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    client_secret: Annotated[SecretStr, Field(min_length=1)]
    scopes: Annotated[list[str], Field(min_length=1, max_length=50, description="Short names or full scopes")]
