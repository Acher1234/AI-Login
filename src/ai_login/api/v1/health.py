from fastapi import APIRouter

from ai_login.models.responses.health import HealthResponse
from ai_login.service.health import HealthService

router = APIRouter(tags=["health"])


@router.get("/health")
def get_health() -> HealthResponse:
    return HealthService.get_health()
