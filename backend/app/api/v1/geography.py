from __future__ import annotations

from collections.abc import AsyncGenerator
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Response, status

from app.core.config import Settings, get_settings
from app.core.database import get_session_factory
from app.repositories.geography import (
    GeographyRepository,
    InMemoryGeographyRepository,
    PostgisGeographyRepository,
)
from app.schemas.geography import (
    AdminLevel,
    DistrictDetailDTO,
    DistrictSummaryDTO,
    GeoJsonFeatureCollectionDTO,
    SpatialResolutionDTO,
    SupportedLocale,
)
from app.services.geography import GeographyService

router = APIRouter(prefix="/geography", tags=["Geography"])


@lru_cache(maxsize=1)
def _get_in_memory_repository() -> GeographyRepository:
    return InMemoryGeographyRepository()


async def _get_default_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AsyncGenerator[GeographyRepository, None]:
    if settings.data_backend == "postgres":
        async with get_session_factory()() as session:
            yield PostgisGeographyRepository(session)
        return
    yield _get_in_memory_repository()


def get_geography_service(
    repo: Annotated[GeographyRepository, Depends(_get_default_repository)],
) -> GeographyService:
    return GeographyService(repo)


def _resolve_locale(
    lang: SupportedLocale | None,
    accept_language: str | None,
) -> SupportedLocale:
    if lang is not None:
        return lang
    if accept_language:
        lower = accept_language.lower()
        if lower.startswith("si"):
            return "si"
        if lower.startswith("ta"):
            return "ta"
    return "en"


@router.get(
    "/districts",
    response_model=list[DistrictSummaryDTO],
    summary="List all 25 Sri Lankan administrative districts",
)
async def list_districts(
    service: Annotated[GeographyService, Depends(get_geography_service)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> list[DistrictSummaryDTO]:
    locale = _resolve_locale(lang, accept_language)
    return await service.list_districts(locale=locale)


@router.get(
    "/districts/{code}",
    response_model=DistrictDetailDTO,
    summary="Get district metadata and MOH areas (including CMC flag for Colombo)",
)
async def get_district_detail(
    code: str,
    service: Annotated[GeographyService, Depends(get_geography_service)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> DistrictDetailDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.get_district_detail(code=code, locale=locale)


@router.get(
    "/boundaries",
    response_model=GeoJsonFeatureCollectionDTO,
    summary="Get GeoJSON boundaries by administrative level with ETag caching",
)
async def get_boundaries(
    response: Response,
    service: Annotated[GeographyService, Depends(get_geography_service)],
    level: Annotated[AdminLevel, Query()] = "district",
    parent_code: Annotated[str | None, Query()] = None,
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
    if_none_match: Annotated[str | None, Header()] = None,
) -> GeoJsonFeatureCollectionDTO | Response:
    locale = _resolve_locale(lang, accept_language)
    collection, etag = await service.get_boundaries_geojson(
        level=level,
        locale=locale,
        parent_code=parent_code,
    )
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "public, max-age=3600, stale-while-revalidate=86400"
    if if_none_match and if_none_match.strip() == etag:
        return Response(
            status_code=status.HTTP_304_NOT_MODIFIED,
            headers={
                "ETag": etag,
                "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
            },
        )
    return collection


@router.get(
    "/resolve",
    response_model=SpatialResolutionDTO,
    summary="Resolve WGS-84 coordinates to Sri Lanka District, MOH area, and GN division",
)
async def resolve_coordinate(
    service: Annotated[GeographyService, Depends(get_geography_service)],
    lat: Annotated[float, Query(ge=-90.0, le=90.0)],
    lng: Annotated[float, Query(ge=-180.0, le=180.0)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> SpatialResolutionDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.resolve_coordinate(lat=lat, lng=lng, locale=locale)
