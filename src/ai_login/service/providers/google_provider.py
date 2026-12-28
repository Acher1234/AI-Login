from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
from pydantic import SecretStr, ValidationError
from starlette.websockets import WebSocket

from ai_login.config import get_settings
from ai_login.const.google import (
    AUTHORIZE_URL,
    CLIENT_ID_SUFFIX,
    FULL_SCOPE_PATTERN,
    OTHER_SCOPES,
    SCOPE_PREFIX,
    SERVICE_SCOPES,
    TOKEN_URL,
)
from ai_login.models.domain.google_sign_in import GoogleSignInRequest
from ai_login.models.domain.google_token import GoogleTokenResponse
from ai_login.models.domain.mode import Mode
from ai_login.models.domain.sign_in import Credentials, OAuthConnection, Tokens
from ai_login.models.errors.google_error import GoogleErrorResponse
from ai_login.models.errors.invalid_request import InvalidRequestError
from ai_login.models.errors.sign_in_failed import SignInFailedError
from ai_login.service.providers.base_oauth_provider import BaseOAuthProvider


class GoogleProvider(BaseOAuthProvider):
    def __init__(self, http: httpx.AsyncClient) -> None:
        """Raises if the company's client or scopes are invalid, so the server does not start."""
        super().__init__()
        self._http = http
        self._redirect_uri = get_settings().google_callback_url
        self._company = self._company_request()

    def start(self, connection_id: str, socket: WebSocket, message: str) -> str:
        request = self._company or self._read_message(message)
        connection = OAuthConnection(
            state=connection_id,
            socket=socket,
            client_id=request.client_id,
            client_secret=request.client_secret,
            scopes=request.scopes,
        )
        self._connections[connection_id] = connection
        return self._auth_url(connection)

    async def complete(self, connection: OAuthConnection, code: str, error: str) -> Credentials:
        self._check_callback(code, error)
        return Credentials(
            client_id=connection.client_id,
            client_secret=connection.client_secret if self.mode is Mode.RELAY else None,
            tokens=await self._exchange_code(connection, code),
        )

    async def refresh(self, refresh_token: SecretStr) -> Tokens:
        """Get a new access token with the company's client. Enterprise mode only."""
        if self._company is None:
            raise InvalidRequestError("Relay mode: renew the token directly with Google, with your own OAuth client")
        data = {
            "client_id": self._company.client_id,
            "client_secret": self._company.client_secret.get_secret_value(),
            "refresh_token": refresh_token.get_secret_value(),
            "grant_type": "refresh_token",
        }
        return await self._request_tokens(data, self._company.scopes)

    def _company_request(self) -> GoogleSignInRequest | None:
        """The company's client and scopes, from the settings. None in relay mode."""
        google = get_settings().google
        if google is None:
            return None
        return self._check(
            GoogleSignInRequest(client_id=google.client_id, client_secret=google.client_secret, scopes=google.scopes)
        )

    def _read_message(self, message: str) -> GoogleSignInRequest:
        """Relay mode: the client and scopes sent by the agent."""
        try:
            return self._check(GoogleSignInRequest.model_validate_json(message))
        except ValidationError as exc:
            # Only the names of the wrong fields: the values can be secrets.
            fields = {".".join(map(str, error["loc"])) for error in exc.errors()} - {""}
            problem = f" (check: {', '.join(sorted(fields))})" if fields else ""
            raise InvalidRequestError(f"Relay mode: send client_id, client_secret and scopes{problem}") from None

    def _check(self, request: GoogleSignInRequest) -> GoogleSignInRequest:
        if not request.client_id.endswith(CLIENT_ID_SUFFIX):
            raise InvalidRequestError("client_id is not a Google OAuth client id")
        return request.model_copy(update={"scopes": self._expand_scopes(request.scopes)})

    @staticmethod
    def _expand_scopes(names: Iterable[str]) -> tuple[str, ...]:
        """Turn short names and full scopes into sorted, unique full scopes."""
        scopes: set[str] = set()
        for name in names:
            if name in SERVICE_SCOPES:
                scopes.update(SCOPE_PREFIX + scope for scope in SERVICE_SCOPES[name])
            elif name in OTHER_SCOPES or FULL_SCOPE_PATTERN.fullmatch(name):
                scopes.add(name)
            else:
                raise InvalidRequestError(f"Unsupported Google scope: {name}")
        return tuple(sorted(scopes))

    def _auth_url(self, connection: OAuthConnection) -> str:
        params = {
            "client_id": connection.client_id,
            "redirect_uri": self._redirect_uri,
            "response_type": "code",
            "scope": " ".join(connection.scopes),
            "state": connection.state,
            "code_challenge": connection.code_challenge,
            "code_challenge_method": "S256",
            # Both are needed to always get a refresh token.
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{AUTHORIZE_URL}?{urlencode(params)}"

    async def _exchange_code(self, connection: OAuthConnection, code: str) -> Tokens:
        data = {
            "client_id": connection.client_id,
            "client_secret": connection.client_secret.get_secret_value(),
            "code": code,
            "code_verifier": connection.code_verifier.get_secret_value(),
            "grant_type": "authorization_code",
            "redirect_uri": self._redirect_uri,
        }
        return await self._request_tokens(data, connection.scopes)

    async def _request_tokens(self, data: dict[str, str], scopes: tuple[str, ...]) -> Tokens:
        """`scopes`: the ones requested, used if Google does not say which were granted."""
        try:
            response = await self._http.post(TOKEN_URL, data=data)
        except httpx.HTTPError:
            raise SignInFailedError("Google could not be reached") from None
        if response.status_code != 200:
            raise SignInFailedError(f"Google refused the request: {self._error_code(response)}")
        try:
            token = GoogleTokenResponse.model_validate_json(response.content)
        except ValidationError:
            raise SignInFailedError("Google sent an unexpected answer") from None
        return Tokens(
            access_token=token.access_token,
            refresh_token=token.refresh_token,
            expiry=datetime.now(UTC) + timedelta(seconds=token.expires_in),
            # The user may grant only some of the requested scopes.
            scopes=scopes if token.scope is None else tuple(token.scope.split()),
            token_uri=TOKEN_URL,
        )

    @staticmethod
    def _error_code(response: httpx.Response) -> str:
        try:
            return GoogleErrorResponse.model_validate_json(response.content).error
        except ValidationError:
            return f"HTTP {response.status_code}"
