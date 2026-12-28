from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect

from ai_login.api.utils.agent_socket import AgentSocket
from ai_login.models.domain.mode import Mode
from ai_login.models.errors.base import AppError
from ai_login.models.requests.google_refresh import GoogleRefreshRequest
from ai_login.models.responses.google_connection import AuthUrlMessage, ConnectedMessage
from ai_login.models.responses.google_refresh import GoogleRefreshResponse
from ai_login.service.providers.google_provider import GoogleProvider

router = APIRouter(prefix="/google", tags=["google"])


@router.websocket("/create_new_connection")
async def create_new_connection(websocket: WebSocket) -> None:
    """One sign-in per socket. The credentials are sent by the Google callback, which then closes the socket."""
    google: GoogleProvider = websocket.app.state.google
    connection_id = google.new_id()
    try:
        await websocket.accept()
        try:
            await AgentSocket.send(websocket, ConnectedMessage(id=connection_id, mode=google.mode))
            message = await AgentSocket.receive_first(websocket) if google.mode is Mode.RELAY else ""
            auth_url = google.start(connection_id, websocket, message)
            await AgentSocket.send(websocket, AuthUrlMessage(id=connection_id, auth_url=auth_url))
            while True:  # Until the socket is closed, by the agent or by the callback.
                await AgentSocket.receive(websocket)
                google.refuse_message(connection_id)
        except AppError as exc:
            await AgentSocket.refuse(websocket, connection_id, exc)
    except WebSocketDisconnect:
        pass  # The socket is closed: nothing left to do.
    finally:
        google.cancel(connection_id)


@router.post("/refresh")
async def refresh(request: Request, body: GoogleRefreshRequest) -> GoogleRefreshResponse:
    """Enterprise mode only: get a new access token, with the client secret that only the server has."""
    google: GoogleProvider = request.app.state.google
    tokens = await google.refresh(body.refresh_token)
    return GoogleRefreshResponse(
        token=tokens.access_token.get_secret_value(), expiry=tokens.expiry, scopes=tokens.scopes
    )
