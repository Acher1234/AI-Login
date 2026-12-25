from typing import Annotated

from fastapi import APIRouter, Depends

from ai_login.config import Settings, get_settings
from ai_login.models.responses.health import HealthResponse
from ai_login.service.health import HealthService

router = APIRouter(tags=["health"])


@router.get("/health")
def get_health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    return HealthService.get_health(settings)
