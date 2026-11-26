from __future__ import annotations

from fastapi import APIRouter, status

from app.core.config import get_settings
from app.core.errors import AppError
from app.schemas.health import FeatureFlagsDTO, PlatformInfoResponse

router = APIRouter(tags=["System"])


@router.get(
    "/system/info",
    response_model=PlatformInfoResponse,
    summary="Platform metadata, supported locales, and feature flags",
)
async def platform_info() -> PlatformInfoResponse:
    settings = get_settings()
    return PlatformInfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timezone=settings.app_timezone,
        supported_locales=["si", "ta", "en"],
        features=FeatureFlagsDTO(
            ai_breeding_finder=settings.feature_ai_breeding_finder,
            forecasting=settings.feature_forecasting,
        ),
    )


@router.post(
    "/inspections",
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
    summary="Reserved Phase 9 endpoint — AI Breeding-Site Finder",
)
async def reserved_inspections() -> None:
    raise AppError(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        title="Feature Deferred",
        detail="AI Breeding-Site Finder is scheduled for Phase 9 and is disabled in Phase 1.",
        error_type="https://denguewatch.lk/errors/feature-deferred",
    )


@router.get(
    "/forecast",
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
    summary="Reserved Phase 10 endpoint — 1–2 Year Dengue Forecasting",
)
async def reserved_forecast() -> None:
    raise AppError(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        title="Feature Deferred",
        detail="1–2 Year Forecasting is scheduled for Phase 10 and is disabled in Phase 1.",
        error_type="https://denguewatch.lk/errors/feature-deferred",
    )
