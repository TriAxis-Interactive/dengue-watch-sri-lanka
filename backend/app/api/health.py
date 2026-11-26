from __future__ import annotations

import asyncio

from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.core.database import check_database_health
from app.core.redis_client import check_redis_health
from app.core.storage import check_storage_health
from app.schemas.health import DependencyCheck, LivenessResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", response_model=LivenessResponse, summary="Service liveness probe")
async def liveness() -> LivenessResponse:
    settings = get_settings()
    return LivenessResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Dependency readiness probe (PostGIS, Redis, S3)",
)
async def readiness(response: Response) -> ReadinessResponse:
    (db_ok, db_detail), (redis_ok, redis_detail), (s3_ok, s3_detail) = await asyncio.gather(
        check_database_health(),
        check_redis_health(),
        check_storage_health(),
    )

    checks = {
        "database": DependencyCheck(healthy=db_ok, detail=db_detail),
        "redis": DependencyCheck(healthy=redis_ok, detail=redis_detail),
        "storage": DependencyCheck(healthy=s3_ok, detail=s3_detail),
    }
    all_healthy = all(item.healthy for item in checks.values())
    if not all_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if all_healthy else "degraded",
        checks=checks,
    )
