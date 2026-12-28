import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from ai_login.api.agent_socket import AgentSocket
from ai_login.config import get_settings
from ai_login.models.domain.google_sign_in import GoogleSignInRequest
from ai_login.models.domain.mode import Mode
from ai_login.models.domain.sign_in import OAuthClient
from ai_login.models.errors.base import AppError
from ai_login.models.errors.invalid_request import InvalidRequestError
from ai_login.models.requests.google_connection import GoogleConnectionRequest
from ai_login.models.responses.google_connection import AuthUrlMessage, ConnectedMessage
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
            request = await _receive_request(websocket) if google.mode is Mode.RELAY else None
            auth_url = google.start(connection_id, websocket, request)
            await AgentSocket.send(websocket, AuthUrlMessage(id=connection_id, auth_url=auth_url))
            while True:  # Until the socket is closed, by the agent or by the callback.
                await AgentSocket.receive(websocket)
                # If the callback already took the connection, it is the one that answers.
                if google.cancel(connection_id):
                    raise InvalidRequestError(
                        "Enterprise mode: the server holds the OAuth client, send nothing"
                        if google.mode is Mode.ENTERPRISE
                        else "The sign-in has already started: open a new connection for another one"
                    )
        except AppError as exc:
            await AgentSocket.refuse(websocket, connection_id, exc)
    except WebSocketDisconnect:
        pass  # The socket is closed: nothing left to do.
    finally:
        google.cancel(connection_id)


async def _receive_request(websocket: WebSocket) -> GoogleSignInRequest:
    try:
        text = await asyncio.wait_for(AgentSocket.receive(websocket), get_settings().request_timeout)
        data = GoogleConnectionRequest.model_validate_json(text)
    except TimeoutError:
        raise InvalidRequestError("Relay mode: send client_id, client_secret and scopes") from None
    except ValidationError as exc:
        fields = {".".join(map(str, error["loc"])) for error in exc.errors()} - {""}
        problem = f" (check: {', '.join(sorted(fields))})" if fields else ""
        raise InvalidRequestError(f"Relay mode: send client_id, client_secret and scopes{problem}") from None
    client = OAuthClient(client_id=data.client_id, client_secret=data.client_secret)
    return GoogleSignInRequest(client=client, scopes=tuple(data.scopes))
