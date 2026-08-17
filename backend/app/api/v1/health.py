from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.engine import check_dependencies
from app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint. Returns service status and dependency availability."""
    deps = check_dependencies()
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        app_version=settings.APP_VERSION,
        **deps,
    )
