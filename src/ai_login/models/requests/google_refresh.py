from typing import Annotated

from pydantic import BaseModel, Field, SecretStr


class GoogleRefreshRequest(BaseModel):
    refresh_token: Annotated[SecretStr, Field(min_length=1)]
