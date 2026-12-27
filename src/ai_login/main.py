from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
import uvicorn
from fastapi import FastAPI

from ai_login.api.google import router as google_router
from ai_login.api.v1.router import router as v1_router
from ai_login.config import get_settings
from ai_login.dal.sessions import SessionDal
from ai_login.models.domain.mode import Mode
from ai_login.service.providers.google import GoogleProvider
from ai_login.service.sign_in import SignInService
from ai_login.telemetry.logger import Log
from ai_login.telemetry.setup import Telemetry

log = Log.get_logger(__name__)


def create_app(transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    """`transport` lets tests replace the calls to Google."""
    settings = get_settings()
    http = httpx.AsyncClient(transport=transport, timeout=10)
    sign_in = SignInService(
        settings,
        SessionDal(settings.session_ttl, settings.max_sessions),
        GoogleProvider(http, settings.google_callback_url),
    )
    telemetry = Telemetry(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        telemetry.start()
        log.info("%s started in %s mode", settings.service_name, settings.mode)
        if settings.mode is Mode.ENTERPRISE and not settings.api_keys:
            log.warning("No AI_LOGIN_API_KEYS: anyone who reaches this server can use the company's OAuth client")
        yield
        await http.aclose()
        telemetry.shutdown()

    app = FastAPI(title=settings.service_name, lifespan=lifespan)
    app.state.sign_in = sign_in
    app.include_router(v1_router)
    app.include_router(google_router)
    telemetry.instrument(app)
    return app


def run() -> None:
    settings = get_settings()
    # log_config=None: uvicorn logs go through the root logger, hence OpenTelemetry.
    uvicorn.run("ai_login.main:create_app", factory=True, host=settings.host, port=settings.port, log_config=None)
