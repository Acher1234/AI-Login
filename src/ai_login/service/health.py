from ai_login.config import Settings
from ai_login.models.responses.health import HealthResponse
from ai_login.telemetry.logger import Log

log = Log.get_logger(__name__)


class HealthService:
    @staticmethod
    def get_health(settings: Settings) -> HealthResponse:
        log.debug("health check")
        return HealthResponse(status="ok", service=settings.service_name)
