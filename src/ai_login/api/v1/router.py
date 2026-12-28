from fastapi import APIRouter

from ai_login.api.v1 import google_connection, health

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(google_connection.router)
