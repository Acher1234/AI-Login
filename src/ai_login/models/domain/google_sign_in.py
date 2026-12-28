from typing import Annotated

from pydantic import Field, SecretStr, StringConstraints

from ai_login.models.domain.sign_in import SignInRequest


class GoogleSignInRequest(SignInRequest):
    """The message an agent sends in relay mode. In enterprise mode, it is built from the settings."""

    client_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    client_secret: Annotated[SecretStr, Field(min_length=1)]
    # Short names (gmail) or full scopes.
    scopes: Annotated[tuple[str, ...], Field(min_length=1, max_length=50)]
