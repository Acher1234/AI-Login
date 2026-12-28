from ai_login.config import get_settings
from ai_login.models.responses.health import HealthResponse
from ai_login.telemetry.logger import Log

log = Log.get_logger(__name__)


class HealthService:
    @staticmethod
    def get_health() -> HealthResponse:
        log.debug("health check")
        return HealthResponse(status="ok", service=get_settings().service_name)
