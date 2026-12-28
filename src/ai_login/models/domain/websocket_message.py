from enum import StrEnum

from pydantic import BaseModel


class WebSocketMessageType(StrEnum):
    RECEIVE = "websocket.receive"
    DISCONNECT = "websocket.disconnect"


class WebSocketMessage(BaseModel):
    """What the server gets from a WebSocket."""

    type: WebSocketMessageType
    text: str | None = None
    # Why the socket was closed.
    code: int | None = None
