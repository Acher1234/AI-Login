import json
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ai_login.const.telemetry import MAX_BODY_BYTES
from ai_login.telemetry.logger import Log

log = Log.get_logger(__name__)


class BodyMasker:
    """Describe a JSON body: every field name, but only the values of the chosen fields."""

    def __init__(self, visible: frozenset[str]) -> None:
        self._visible = visible

    def describe(self, body: bytes) -> str:
        if len(body) > MAX_BODY_BYTES:
            return f"<over {MAX_BODY_BYTES} bytes>"
        try:
            return json.dumps(self._mask(json.loads(body), ""))
        except (ValueError, RecursionError):
            return f"<not JSON: {len(body)} bytes>"

    def _mask(self, value: Any, path: str) -> Any:
        """`path` is dotted (`client_secret.client_id`). Items of a list have the path of the list."""
        if isinstance(value, dict):
            return {key: self._mask(item, f"{path}.{key}" if path else key) for key, item in value.items()}
        if isinstance(value, list):
            return [self._mask(item, path) for item in value]
        if value is None or path in self._visible:
            return value
        if isinstance(value, str):
            return f"<str:{len(value)}>"
        return f"<{type(value).__name__}>"


class BodyLogMiddleware:
    """Log the masked body of each request, response and WebSocket message."""

    def __init__(self, app: ASGIApp, visible: frozenset[str]) -> None:
        self._app = app
        self._masker = BodyMasker(visible)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self._app(scope, receive, send)
            return
        name = f"{scope.get('method', 'WebSocket')} {scope['path']}"
        request, response = bytearray(), bytearray()
        status = 0

        async def logged_receive() -> Message:
            message = await receive()
            if message["type"] == "http.request":
                self._collect(f"{name} request", request, message)
            elif message["type"] == "websocket.receive":
                self._log(f"{name} received", self._payload(message))
            return message

        async def logged_send(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            elif message["type"] == "http.response.body":
                self._collect(f"{name} response {status}", response, message)
            elif message["type"] == "websocket.send":
                self._log(f"{name} sent", self._payload(message))
            await send(message)

        await self._app(scope, logged_receive, logged_send)

    def _collect(self, label: str, buffer: bytearray, message: Message) -> None:
        """Join the chunks of a body, then log it. Keeps just enough to know that it is too big."""
        room = MAX_BODY_BYTES + 1 - len(buffer)
        buffer += message.get("body", b"")[:room]
        if not message.get("more_body", False):
            self._log(label, bytes(buffer))

    def _log(self, label: str, body: bytes) -> None:
        if body:
            log.info("%s body: %s", label, self._masker.describe(body))

    @staticmethod
    def _payload(message: Message) -> bytes:
        return message.get("bytes") or (message.get("text") or "").encode()
