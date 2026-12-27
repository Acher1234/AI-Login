from fastapi import APIRouter

from ai_login.api.v1 import connection, health

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(connection.router)
