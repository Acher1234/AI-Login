import re
import secrets

from ai_login.config import Settings
from ai_login.dal.sessions import SessionDal
from ai_login.models.domain.mode import Mode
from ai_login.models.domain.sign_in import (
    Credentials,
    OAuthClient,
    SignInRequest,
    SignInResult,
    SignInSession,
    StartedSignIn,
)
from ai_login.service.errors import (
    InvalidApiKeyError,
    InvalidRequestError,
    LinkExpiredError,
    SignInFailedError,
    TooManySignInsError,
)
from ai_login.service.providers.google import GoogleProvider


class SignInService:
    _ERROR_CODE = re.compile(r"[a-z_]{1,64}")

    def __init__(self, settings: Settings, sessions: SessionDal, google: GoogleProvider) -> None:
        """Raises on an invalid company client or scope, so the server does not start with one."""
        self.mode = settings.mode
        self._api_keys = [key.get_secret_value().encode() for key in settings.api_keys]
        self._ttl = settings.session_ttl
        self._sessions = sessions
        self._google = google
        self._company: SignInRequest | None = None
        if settings.google:
            client = OAuthClient(client_id=settings.google.client_id, client_secret=settings.google.client_secret)
            self._company = self._check(SignInRequest(client=client, scopes=settings.google.scopes))

    @staticmethod
    def new_id() -> str:
        return secrets.token_urlsafe(24)

    def check_api_key(self, authorization: str | None) -> None:
        if not self._api_keys:
            return
        scheme, _, key = (authorization or "").partition(" ")
        # Compare with every key, so the time taken says nothing about them.
        matches = [secrets.compare_digest(key.strip().encode(), known) for known in self._api_keys]
        if scheme.lower() != "bearer" or not any(matches):
            raise InvalidApiKeyError("Invalid or missing API key")

    async def start(self, session_id: str, request: SignInRequest | None) -> StartedSignIn:
        """`request` is the agent's client and scopes: required in relay mode, refused in enterprise mode."""
        if self.mode is Mode.ENTERPRISE and request:
            raise InvalidRequestError("Enterprise mode: the server holds the OAuth client, send nothing")
        chosen = self._company or (self._check(request) if request else None)
        if chosen is None:
            raise InvalidRequestError("Relay mode: send client_id, client_secret and scopes")
        session = SignInSession(id=session_id, client=chosen.client, scopes=chosen.scopes)
        if not await self._sessions.add(session):
            raise TooManySignInsError("Too many sign-ins in progress, try again later")
        return StartedSignIn(auth_url=self._google.auth_url(session), expires_in=self._ttl)

    async def complete(self, state: str, code: str, error: str) -> None:
        """Handle the provider's callback, and give the result to the waiting agent."""
        session = await self._sessions.claim(state)
        if session is None:
            raise LinkExpiredError("This sign-in link is no longer valid. Ask for a new one.")
        try:
            if error or not code:
                # `error` comes from the URL: anyone can write it, and an agent will read it.
                raise SignInFailedError(
                    f"Sign-in refused: {error if self._ERROR_CODE.fullmatch(error) else 'unknown error'}"
                )
            tokens = await self._google.exchange_code(session, code)
        except SignInFailedError as exc:
            await self._sessions.finish(session.id, SignInResult(error=exc.detail))
            raise
        credentials = Credentials(
            client_id=session.client.client_id,
            client_secret=session.client.client_secret if self.mode is Mode.RELAY else None,
            tokens=tokens,
        )
        if not await self._sessions.finish(session.id, SignInResult(credentials=credentials)):
            raise LinkExpiredError("The agent is no longer waiting for this sign-in. Ask for a new link.")

    async def wait(self, session_id: str) -> Credentials:
        result = await self._sessions.wait(session_id)
        if result is None:
            raise LinkExpiredError("The user did not finish the sign-in in time")
        if result.credentials is None:
            raise SignInFailedError(result.error or "Sign-in failed")
        return result.credentials

    async def cancel(self, session_id: str) -> None:
        await self._sessions.drop(session_id)

    @staticmethod
    def _check(request: SignInRequest) -> SignInRequest:
        GoogleProvider.check_client(request.client)
        return SignInRequest(client=request.client, scopes=GoogleProvider.expand_scopes(request.scopes))
