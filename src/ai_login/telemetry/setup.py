"""Single entry point to OpenTelemetry for the application."""

import logging

from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.sdk.resources import SERVICE_NAME, Resource

from ai_login.config import Settings
from ai_login.telemetry.logger import Log
from ai_login.telemetry.traces import Trace


class Telemetry:
    def __init__(self, settings: Settings) -> None:
        resource = Resource.create({SERVICE_NAME: settings.service_name})
        self._level = settings.log_level
        self._logger_provider = Log.create_provider(resource, settings.otlp_endpoint)
        self._tracer_provider = Trace.create_provider(resource, settings.otlp_endpoint)
        self._handler = LoggingHandler(logger_provider=self._logger_provider)

    def instrument(self, app: FastAPI) -> None:
        """Trace requests, so logs emitted while handling one carry its trace id."""
        FastAPIInstrumentor.instrument_app(app, tracer_provider=self._tracer_provider)

    def start(self) -> None:
        root = logging.getLogger()
        root.setLevel(self._level)
        root.addHandler(self._handler)
        # The OTLP exporter uses urllib3: its debug logs would feed back into the exporter.
        logging.getLogger("urllib3").setLevel(logging.INFO)

    def shutdown(self) -> None:
        logging.getLogger().removeHandler(self._handler)
        self._logger_provider.shutdown()
        self._tracer_provider.shutdown()
