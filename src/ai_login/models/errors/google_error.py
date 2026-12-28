from pydantic import BaseModel


class GoogleErrorResponse(BaseModel):
    """What Google's token endpoint returns when it refuses."""

    error: str
