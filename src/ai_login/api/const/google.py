"""Google routes. Not versioned: the callback URL is registered in each Google OAuth client."""

from fastapi import APIRouter, Request, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from ai_login.api.utils.agent_socket import AgentSocket
from ai_login.config import get_settings
from ai_login.models.errors.base import AppError
from ai_login.models.errors.link_expired import LinkExpiredError
from ai_login.models.responses.google import GoogleCallbackResponse
from ai_login.models.responses.google_connection import CredentialsResponse, DoneMessage
from ai_login.service.providers.google_provider import GoogleProvider
from ai_login.ui.page import Page

router = APIRouter(prefix="/api/google", tags=["google"])


@router.get("/get_google_callback")
def get_google_callback() -> GoogleCallbackResponse:
    """The redirect URI to register on the Google OAuth client."""
    return GoogleCallbackResponse(callback_url=get_settings().google_callback_url)


@router.get("/callback", response_class=HTMLResponse)
async def callback(request: Request, state: str = "", code: str = "", error: str = "") -> HTMLResponse:
    """Google sends the user's browser here. The credentials go to the agent's socket, never to the browser."""
    google: GoogleProvider = request.app.state.google
    try:
        connection = google.take(state)
    except LinkExpiredError as exc:
        return Page.render("link_expired", exc.detail, status_code=400)
    try:
        try:
            credentials = await google.complete(connection, code, error)
        except AppError as exc:
            await AgentSocket.refuse(connection.socket, connection.state, exc)
            return Page.render("sign_in_failed", exc.detail, status_code=400)
        message = DoneMessage(
            id=connection.state, mode=google.mode, credentials=CredentialsResponse.from_domain(credentials)
        )
        await AgentSocket.send(connection.socket, message)
        await connection.socket.close()
    except WebSocketDisconnect:
        return Page.render("link_expired", "The agent is no longer waiting. Ask for a new link.", status_code=400)
    return Page.render("signed_in")
