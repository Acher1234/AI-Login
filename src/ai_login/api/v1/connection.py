import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ValidationError

from ai_login.api.dependencies import SignInServiceDep
from ai_login.models.domain.mode import Mode
from ai_login.models.domain.sign_in import Credentials, OAuthClient, SignInRequest
from ai_login.models.requests.connection import ConnectionRequest
from ai_login.models.responses.connection import (
    AuthUrlMessage,
    ConnectedMessage,
    CredentialsResponse,
    DoneMessage,
    ErrorMessage,
)
from ai_login.service.errors import AppError, InvalidRequestError
from ai_login.service.sign_in import SignInService

router = APIRouter(tags=["connection"])

# Relay mode: how long the agent has to send its OAuth client.
REQUEST_TIMEOUT = 30.0


@router.websocket("/create_new_connection")
async def create_new_connection(websocket: WebSocket, service: SignInServiceDep) -> None:
    """One sign-in per socket. Closing the socket cancels the sign-in."""
    connection_id = service.new_id()
    try:
        await websocket.accept()
        try:
            service.check_api_key(websocket.headers.get("authorization"))
            await _send(websocket, ConnectedMessage(id=connection_id, mode=service.mode))
            request = await _receive_request(websocket) if service.mode is Mode.RELAY else None
            started = await service.start(connection_id, request)
            await _send(
                websocket, AuthUrlMessage(id=connection_id, auth_url=started.auth_url, expires_in=started.expires_in)
            )
            credentials = await _wait(websocket, service, connection_id)
            await _send(
                websocket,
                DoneMessage(
                    id=connection_id, mode=service.mode, credentials=CredentialsResponse.from_domain(credentials)
                ),
            )
            await websocket.close()
        except AppError as exc:
            await _send(websocket, ErrorMessage(id=connection_id, error=exc.detail))
            await websocket.close(code=4000 + exc.status_code)
    except WebSocketDisconnect:
        pass  # The agent left.
    finally:
        await service.cancel(connection_id)


async def _send(websocket: WebSocket, message: BaseModel) -> None:
    await websocket.send_text(message.model_dump_json(exclude_none=True))


async def _receive(websocket: WebSocket) -> str:
    message = await websocket.receive()
    if message["type"] == "websocket.disconnect":
        raise WebSocketDisconnect(message.get("code", 1005))
    return message.get("text") or ""


async def _receive_request(websocket: WebSocket) -> SignInRequest:
    try:
        text = await asyncio.wait_for(_receive(websocket), REQUEST_TIMEOUT)
        data = ConnectionRequest.model_validate_json(text)
    except TimeoutError:
        raise InvalidRequestError("Relay mode: send client_id, client_secret and scopes") from None
    except ValidationError as exc:
        fields = {".".join(map(str, error["loc"])) for error in exc.errors()} - {""}
        problem = f" (check: {', '.join(sorted(fields))})" if fields else ""
        raise InvalidRequestError(f"Relay mode: send client_id, client_secret and scopes{problem}") from None
    client = OAuthClient(client_id=data.client_id, client_secret=data.client_secret)
    return SignInRequest(client=client, scopes=tuple(data.scopes))


async def _wait(websocket: WebSocket, service: SignInService, connection_id: str) -> Credentials:
    """Wait for the user, while watching the socket: the agent may leave, or send something it should not."""
    result = asyncio.create_task(service.wait(connection_id))
    received = asyncio.create_task(_receive(websocket))
    try:
        await asyncio.wait({result, received}, return_when=asyncio.FIRST_COMPLETED)
        if result.done():
            return result.result()
        received.result()  # Raises if the agent left.
        if service.mode is Mode.ENTERPRISE:
            raise InvalidRequestError("Enterprise mode: the server holds the OAuth client, send nothing")
        raise InvalidRequestError("The sign-in has already started: open a new connection for another one")
    finally:
        for task in (result, received):
            task.cancel()
        # Not gather(): it hides who asked for a cancellation, and the framework relies on that.
        await asyncio.wait({result, received})
        for task in (result, received):
            if not task.cancelled():
                task.exception()  # Mark it as seen, or asyncio logs it.
