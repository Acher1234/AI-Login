import asyncio

from ai_login.models.domain.sign_in import SignInResult, SignInSession


class _Entry:
    def __init__(self, session: SignInSession, timer: asyncio.TimerHandle) -> None:
        self.session: SignInSession | None = session
        self.timer = timer
        self.result: SignInResult | None = None
        self.done = asyncio.Event()


class SessionDal:
    """Pending sign-ins, in memory: one uvicorn worker only. Each one is deleted when it expires."""

    def __init__(self, ttl: float, max_sessions: int) -> None:
        self._ttl = ttl
        self._max_sessions = max_sessions
        self._entries: dict[str, _Entry] = {}

    async def add(self, session: SignInSession) -> bool:
        """Return False when the store is full."""
        if len(self._entries) >= self._max_sessions:
            return False
        timer = asyncio.get_running_loop().call_later(self._ttl, self._remove, session.id)
        self._entries[session.id] = _Entry(session, timer)
        return True

    async def claim(self, session_id: str) -> SignInSession | None:
        """Take the session and its secrets out. Only the first call gets it, so a callback works once."""
        entry = self._entries.get(session_id)
        if entry is None:
            return None
        session, entry.session = entry.session, None
        return session

    async def finish(self, session_id: str, result: SignInResult) -> bool:
        """Wake the waiter. Return False when nobody can receive the result any more."""
        entry = self._entries.get(session_id)
        if entry is None:
            return False
        entry.result = result
        entry.done.set()
        return True

    async def wait(self, session_id: str) -> SignInResult | None:
        """Wait for the result. Return None when the session expires or is dropped first."""
        entry = self._entries.get(session_id)
        if entry is None:
            return None
        await entry.done.wait()
        return entry.result

    async def drop(self, session_id: str) -> None:
        self._remove(session_id)

    def _remove(self, session_id: str) -> None:
        entry = self._entries.pop(session_id, None)
        if entry:
            entry.timer.cancel()
            entry.done.set()
