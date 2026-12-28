import asyncio

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from starlette.websockets import WebSocketState

from ai_login.config import get_settings
from ai_login.models.errors.base import AppError
from ai_login.models.responses.google_connection import ErrorMessage


class AgentSocket:
    """Talk to an agent. Every method raises WebSocketDisconnect if the agent left."""

    @staticmethod
    async def receive(socket: WebSocket) -> str:
        message = await socket.receive()
        if message["type"] == "websocket.disconnect":
            raise WebSocketDisconnect(message.get("code", 1005))
        return message.get("text") or ""

    @classmethod
    async def receive_first(cls, socket: WebSocket) -> str:
        """Return an empty text if the agent sends nothing in time."""
        try:
            return await asyncio.wait_for(cls.receive(socket), get_settings().request_timeout)
        except TimeoutError:
            return ""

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
