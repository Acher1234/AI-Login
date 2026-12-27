import json
import threading
import time
from collections.abc import Generator
from typing import Annotated

import httpx
import pytest
import uvicorn
from fastapi import Body, WebSocket
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import InMemoryLogRecordExporter, SimpleLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind
from pydantic import ValidationError
from websockets.sync.client import connect

from ai_login.config import Settings
from ai_login.main import create_app
from ai_login.telemetry.bodies import BodyMasker
from ai_login.telemetry.logger import Log
from ai_login.telemetry.redaction import UrlRedactor
from ai_login.telemetry.traces import Trace


class TestUrlRedactor:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ('"GET /callback?code=abc&state=d HTTP/1.1" 200', '"GET /callback HTTP/1.1" 200'),
            ("GET https://example.com/a?token=abc", "GET https://example.com/a"),
            ("GET https://example.com?token=abc", "GET https://example.com"),
            ("is it ready? yes", "is it ready? yes"),
        ],
    )
    def test_strip(self, text: str, expected: str) -> None:
        assert UrlRedactor.strip(text) == expected


class TestBodyMasker:
    def test_shows_only_chosen_fields(self) -> None:
        body = {
            "scopes": ["gmail", "drive"],
            "client_secret": {"client_id": "app", "client_secret": "SECRET"},
            "client_id": "other",
            "count": 3,
            "flag": True,
            "empty": None,
        }
        masker = BodyMasker(frozenset({"scopes", "client_secret", "client_secret.client_id"}))
        assert json.loads(masker.describe(json.dumps(body).encode())) == {
            "scopes": ["gmail", "drive"],
            "client_secret": {"client_id": "app", "client_secret": "<str:6>"},
            "client_id": "<str:5>",
            "count": "<int>",
            "flag": "<bool>",
            "empty": None,
        }

    @pytest.mark.parametrize("body", [b"code=SECRET", b"\xff\xfe", b'"SECRET"', b"[" * 60_000, b"S" * 70_000])
    def test_never_shows_other_bodies(self, body: bytes) -> None:
        assert BodyMasker(frozenset()).describe(body).strip('"').startswith("<")


class TestBodySettings:
    def test_reads_comma_separated_fields(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AI_LOGIN_LOG_BODY_FIELDS", "scopes, client_secret.client_id")
        assert Settings().log_body_fields == {"scopes", "client_secret.client_id"}

    @pytest.mark.parametrize("field", ["token", "client_secret.client_secret", "credentials.refreshToken"])
    def test_rejects_secret_fields(self, field: str, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AI_LOGIN_LOG_BODY_FIELDS", field)
        with pytest.raises(ValidationError, match="cannot be logged"):
            Settings()

    def test_on_by_default(self) -> None:
        assert Settings().body_logs_enabled

    def test_can_be_turned_off(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LOGS_BODY", "false")
        assert not Settings().body_logs_enabled

    def test_off_by_default_with_remote_export(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AI_LOGIN_OTLP_ENDPOINT", "http://localhost:4318")
        assert not Settings().body_logs_enabled

    def test_rejects_remote_export(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LOGS_BODY", "true")
        monkeypatch.setenv("AI_LOGIN_OTLP_ENDPOINT", "http://localhost:4318")
        with pytest.raises(ValidationError, match="local development"):
            Settings()


class TestNoSecretInTelemetry:
    """Uses a real server: the access log comes from uvicorn, not from the app."""

    @pytest.fixture
    def logs(self, monkeypatch: pytest.MonkeyPatch) -> InMemoryLogRecordExporter:
        exporter = InMemoryLogRecordExporter()

        def create_provider(resource: Resource, _endpoint: str | None) -> LoggerProvider:
            provider = LoggerProvider(resource=resource)
            provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
            return provider

        monkeypatch.setattr(Log, "create_provider", create_provider)
        return exporter

    @pytest.fixture
    def spans(self, monkeypatch: pytest.MonkeyPatch) -> InMemorySpanExporter:
        exporter = InMemorySpanExporter()

        def create_provider(resource: Resource, _endpoint: str | None) -> TracerProvider:
            provider = TracerProvider(resource=resource)
            provider.add_span_processor(SimpleSpanProcessor(exporter))
            return provider

        monkeypatch.setattr(Trace, "create_provider", create_provider)
        return exporter

    @pytest.fixture(params=[False, True], ids=["bodies_off", "bodies_on"])
    def log_bodies(self, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> bool:
        monkeypatch.setenv("LOGS_BODY", str(request.param))
        if request.param:
            monkeypatch.setenv("AI_LOGIN_LOG_BODY_FIELDS", "scope")
        return request.param

    @pytest.fixture
    def address(
        self,
        log_bodies: bool,
        logs: InMemoryLogRecordExporter,
        spans: InMemorySpanExporter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> Generator[str]:
        monkeypatch.setenv("AI_LOGIN_LOG_LEVEL", "DEBUG")
        app = create_app()

        @app.post("/echo")
        async def echo(body: Annotated[dict[str, str], Body()]) -> dict[str, str]:
            return body

        @app.websocket("/ws")
        async def ws(websocket: WebSocket) -> None:
            await websocket.accept()
            await websocket.send_text(await websocket.receive_text())
            await websocket.close()

        server = uvicorn.Server(uvicorn.Config(app, port=0, log_config=None))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started:
            assert time.monotonic() < deadline, "server did not start"
            time.sleep(0.01)
        yield f"127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
        server.should_exit = True
        thread.join(timeout=10)

    def test_http_and_websocket(
        self, address: str, log_bodies: bool, logs: InMemoryLogRecordExporter, spans: InMemorySpanExporter
    ) -> None:
        headers = {"Authorization": "Bearer SECRET"}
        assert httpx.get(f"http://{address}/api/v1/health?code=SECRET").status_code == 200
        body = {"key": "SECRET", "scope": "gmail"}
        assert httpx.post(f"http://{address}/echo", json=body, headers=headers).json() == body
        with connect(f"ws://{address}/ws?token=SECRET", additional_headers=headers) as websocket:
            websocket.send(json.dumps(body))
            assert json.loads(websocket.recv()) == body
        # Spans end just after the response is sent.
        deadline = time.monotonic() + 5
        while sum(span.kind is SpanKind.SERVER for span in spans.get_finished_spans()) < 3:
            assert time.monotonic() < deadline, "missing server spans"
            time.sleep(0.01)

        records = [str(item.log_record.body) for item in logs.get_finished_logs()]
        assert any("GET /api/v1/health" in body for body in records)
        assert any("WebSocket /ws" in body for body in records)
        shown = 'body: {"key": "<str:6>", "scope": "gmail"}'
        for label in ("POST /echo request", "POST /echo response 200", "WebSocket /ws received", "WebSocket /ws sent"):
            assert (f"{label} {shown}" in records) is log_bodies
        assert all(span.kind is SpanKind.SERVER for span in spans.get_finished_spans())
        exported = json.dumps([item.to_json() for item in logs.get_finished_logs()])
        exported += json.dumps([span.to_json() for span in spans.get_finished_spans()])
        assert "SECRET" not in exported
