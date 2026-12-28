import asyncio

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ValidationError
from starlette.websockets import WebSocketState

from ai_login.models.domain.websocket_message import WebSocketMessage, WebSocketMessageType
from ai_login.models.errors.base import AppError
from ai_login.models.errors.invalid_request import InvalidRequestError
from ai_login.models.responses.google_connection import ErrorMessage


class AgentSocket:
    """Talk to an agent. Every method raises WebSocketDisconnect if the agent left."""

    @classmethod
    async def receive[ModelT: BaseModel](
        cls, socket: WebSocket, model: type[ModelT], timeout_seconds: float
    ) -> ModelT | None:
        """Return the agent's message as a `model`, or None if nothing comes in time."""
        try:
            message = await asyncio.wait_for(cls.receive_message(socket), timeout_seconds)
        except TimeoutError:
            return None
        try:
            return model.model_validate_json(message.text or "")
        except ValidationError as exc:
            # Only the names of the wrong fields: the values can be secrets.
            fields = {".".join(map(str, error["loc"])) for error in exc.errors()} - {""}
            problem = f" (check: {', '.join(sorted(fields))})" if fields else ""
            raise InvalidRequestError(f"Invalid message: send {', '.join(model.model_fields)}{problem}") from None

    @staticmethod
    async def receive_message(socket: WebSocket) -> WebSocketMessage:
        """Wait for any message, without checking its text."""
        message = WebSocketMessage.model_validate(await socket.receive())
        if message.type is WebSocketMessageType.DISCONNECT:
            raise WebSocketDisconnect(message.code or 1005)
        return message

    @staticmethod
    async def send(socket: WebSocket, message: BaseModel) -> None:
        if socket.client_state is WebSocketState.DISCONNECTED:
            raise WebSocketDisconnect(1006)
        await socket.send_text(message.model_dump_json(exclude_none=True))

    @classmethod
    async def refuse(cls, socket: WebSocket, connection_id: str, error: AppError) -> None:
        """Send the error, then close the socket."""
        await cls.send(socket, ErrorMessage(id=connection_id, error=error.detail))
        await socket.close(code=4000 + error.status_code)
