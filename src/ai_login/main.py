from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ai_login.api.const.google import router as google_router
from ai_login.api.v1.router import router as v1_router
from ai_login.config import get_settings
from ai_login.const.google import HTTP_TIMEOUT
from ai_login.models.errors.base import AppError
from ai_login.service.providers.google_provider import GoogleProvider
from ai_login.telemetry.logger import Log
from ai_login.telemetry.setup import Telemetry

log = Log.get_logger(__name__)


async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


def create_app(transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    """`transport` lets tests replace the calls to Google."""
    settings = get_settings()
    http = httpx.AsyncClient(transport=transport, timeout=HTTP_TIMEOUT)
    google = GoogleProvider(http)
    telemetry = Telemetry()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        telemetry.start()
        log.info("%s started in %s mode", settings.service_name, settings.mode)
        yield
        await http.aclose()
        telemetry.shutdown()

    app = FastAPI(title=settings.service_name, lifespan=lifespan)
    app.state.google = google
    app.exception_handler(AppError)(handle_app_error)
    app.include_router(v1_router)
    app.include_router(google_router)
    telemetry.instrument(app)
    return app


def run() -> None:
    settings = get_settings()
    # log_config=None: uvicorn logs go through the root logger, hence OpenTelemetry.
    uvicorn.run("ai_login.main:create_app", factory=True, host=settings.host, port=settings.port, log_config=None)
