import secrets
from abc import ABC, abstractmethod

from starlette.websockets import WebSocket

from ai_login.config import get_settings
from ai_login.const.oauth import ERROR_CODE_PATTERN
from ai_login.models.domain.sign_in import Credentials, OAuthConnection, SignInRequest
from ai_login.models.errors.link_expired import LinkExpiredError
from ai_login.models.errors.sign_in_failed import SignInFailedError


class BaseOAuthProvider[RequestT: SignInRequest](ABC):
    """What every provider shares: the waiting agents. Each provider implements `start` and `complete`.

    `RequestT` is the provider's own SignInRequest.
    """

    def __init__(self) -> None:
        self.mode = get_settings().mode
        # OAuth state -> connection. In memory: one uvicorn worker only.
        self._connections: dict[str, OAuthConnection] = {}

    @abstractmethod
    def start(self, connection_id: str, socket: WebSocket, request: RequestT | None) -> str:
        """Save the connection and return the link for the user.

        `request` is what the agent sent: required in relay mode, refused in enterprise mode.
        """

    @abstractmethod
    async def complete(self, connection: OAuthConnection, code: str, error: str) -> Credentials:
        """Turn the provider's callback into credentials. Raise SignInFailedError if the sign-in failed."""

    @staticmethod
    def new_id() -> str:
        return secrets.token_urlsafe(24)

    def take(self, state: str) -> OAuthConnection:
        """Take the connection out, so a link works only once. The caller must then answer the agent."""
        connection = self._connections.pop(state, None)
        if connection is None:
            raise LinkExpiredError("This sign-in link is no longer valid. Ask for a new one.")
        return connection

    def cancel(self, connection_id: str) -> bool:
        """Forget the connection: its link stops working. False if a callback already took it."""
        return self._connections.pop(connection_id, None) is not None

    @staticmethod
    def _check_callback(code: str, error: str) -> None:
        if error or not code:
            # `error` comes from the URL: anyone can write it, and an agent will read it.
            reason = error if ERROR_CODE_PATTERN.fullmatch(error) else "unknown error"
            raise SignInFailedError(f"Sign-in refused: {reason}")
