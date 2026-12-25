import logging

from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor, ConsoleLogRecordExporter, SimpleLogRecordProcessor
from opentelemetry.sdk.resources import Resource


class Log:
    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """Return the logger for a module: `log = Log.get_logger(__name__)`."""
        return logging.getLogger(name)

    @staticmethod
    def create_provider(resource: Resource, otlp_endpoint: str | None) -> LoggerProvider:
        """Export logs to the console, and to an OTLP collector when an endpoint is set."""
        provider = LoggerProvider(resource=resource)
        # One JSON object per line on stdout.
        console = ConsoleLogRecordExporter(formatter=lambda record: record.to_json(indent=None) + "\n")
        provider.add_log_record_processor(SimpleLogRecordProcessor(console))
        if otlp_endpoint:
            exporter = OTLPLogExporter(endpoint=f"{otlp_endpoint.rstrip('/')}/v1/logs")
            provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
        return provider
