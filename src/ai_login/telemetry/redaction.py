import copy
import logging
from typing import Any

from opentelemetry.trace import Span

from ai_login.const.telemetry import URL_ATTRIBUTES, URL_QUERY_PATTERN


class UrlRedactor(logging.Filter):
    """Remove query strings from logs and spans: they can carry OAuth codes and session tokens."""

    @staticmethod
    def strip(text: str) -> str:
        return URL_QUERY_PATTERN.sub(r"\1", text)

    def filter(self, record: logging.LogRecord) -> logging.LogRecord:
        message = record.getMessage()
        redacted = self.strip(message)
        if redacted == message:
            return record
        # Copy: other handlers must still see the original record.
        record = copy.copy(record)
        record.msg, record.args = redacted, None
        return record

    @classmethod
    def redact_span(cls, span: Span, _scope: dict[str, Any]) -> None:
        """Server request hook of the FastAPI instrumentation."""
        attributes = getattr(span, "attributes", None) or {}
        for name in URL_ATTRIBUTES:
            if name in attributes:
                span.set_attribute(name, "" if name == "url.query" else cls.strip(str(attributes[name])))
