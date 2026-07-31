from fastapi import APIRouter

from app.core.config import get_settings
from app.core.database import check_database_connection
from app.schemas.health import DatabaseHealthResponse, HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])

settings = get_settings()


@router.get("", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/db", response_model=DatabaseHealthResponse)
def database_health_check() -> DatabaseHealthResponse:
    try:
        check_database_connection()
        return DatabaseHealthResponse(
            status="ok",
            database="connected",
        )
    except Exception as exc:
        return DatabaseHealthResponse(
            status="error",
            database="disconnected",
            detail=str(exc),
        )
