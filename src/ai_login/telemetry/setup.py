"""Single entry point to OpenTelemetry for the application."""

import logging

from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.sdk.resources import SERVICE_NAME, Resource

from ai_login.config import Settings
from ai_login.telemetry.bodies import BodyLogMiddleware
from ai_login.telemetry.logger import Log
from ai_login.telemetry.redaction import UrlRedactor
from ai_login.telemetry.traces import Trace


class Telemetry:
    # At DEBUG these libraries log raw traffic: headers, API keys and WebSocket messages.
    _WIRE_LOGGERS = ("uvicorn.error", "websockets", "httpcore", "urllib3")

    def __init__(self, settings: Settings) -> None:
        resource = Resource.create({SERVICE_NAME: settings.service_name})
        self._level = settings.log_level
        self._log_bodies = settings.body_logs_enabled
        self._log_body_fields = settings.log_body_fields
        self._logger_provider = Log.create_provider(resource, settings.otlp_endpoint)
        self._tracer_provider = Trace.create_provider(resource, settings.otlp_endpoint)
        self._handler = LoggingHandler(logger_provider=self._logger_provider)
        self._handler.addFilter(UrlRedactor())

    def instrument(self, app: FastAPI) -> None:
        """Trace requests, so logs emitted while handling one carry its trace id."""
        if self._log_bodies:
            app.add_middleware(BodyLogMiddleware, visible=self._log_body_fields)
        FastAPIInstrumentor.instrument_app(
            app,
            tracer_provider=self._tracer_provider,
            server_request_hook=UrlRedactor.redact_span,
            # No receive/send spans: they are the only ones whose hooks (client_request_hook,
            # client_response_hook) are given request and response bodies.
            exclude_spans=["receive", "send"],
        )

    def start(self) -> None:
        root = logging.getLogger()
        root.setLevel(self._level)
        root.addHandler(self._handler)
        for name in self._WIRE_LOGGERS:
            logging.getLogger(name).setLevel(max(root.level, logging.INFO))

    def shutdown(self) -> None:
        logging.getLogger().removeHandler(self._handler)
        self._logger_provider.shutdown()
        self._tracer_provider.shutdown()
