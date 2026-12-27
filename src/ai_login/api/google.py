"""Google routes. Not versioned: the callback URL is registered in each Google OAuth client."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from ai_login.api.dependencies import SignInServiceDep
from ai_login.api.pages import ResultPage
from ai_login.config import Settings, get_settings
from ai_login.models.responses.google import GoogleCallbackResponse
from ai_login.service.errors import AppError, LinkExpiredError

router = APIRouter(prefix="/api/google", tags=["google"])


@router.get("/get_google_callback")
def get_google_callback(settings: Annotated[Settings, Depends(get_settings)]) -> GoogleCallbackResponse:
    """The redirect URI to register on the Google OAuth client."""
    return GoogleCallbackResponse(callback_url=settings.google_callback_url)


@router.get("/callback", response_class=HTMLResponse)
async def callback(service: SignInServiceDep, state: str = "", code: str = "", error: str = "") -> HTMLResponse:
    """Google sends the user's browser here."""
    try:
        await service.complete(state, code, error)
    except LinkExpiredError as exc:
        return ResultPage.render("Link expired", exc.detail, status_code=400)
    except AppError as exc:
        return ResultPage.render("Sign-in failed", exc.detail, status_code=400)
    return ResultPage.render("Signed in", "You can close this tab and go back to your agent.")
