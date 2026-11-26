from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response

from app.api.v1.auth import get_identity_repository
from app.api.v1.geography import _get_default_repository as get_geography_repository
from app.api.v1.geography import _resolve_locale
from app.core.config import Settings, get_settings
from app.core.rbac import AuthenticatedActor, require_roles
from app.models.identity import UserRole
from app.repositories.atlas import AtlasRepository, InMemoryAtlasRepository
from app.repositories.geography import GeographyRepository
from app.repositories.identity import IdentityRepository
from app.schemas.atlas import (
    AtlasCasesResponseDTO,
    AtlasCompareResponseDTO,
    AtlasMetric,
    AtlasYearsResponseDTO,
    CsvIngestionRequestDTO,
    CsvIngestionResultDTO,
    DistrictDetailAtlasDTO,
)
from app.schemas.geography import SupportedLocale
from app.services.atlas import AtlasService

router = APIRouter()


@lru_cache(maxsize=1)
def get_atlas_repository() -> AtlasRepository:
    return InMemoryAtlasRepository()


def get_atlas_service(
    atlas_repo: Annotated[AtlasRepository, Depends(get_atlas_repository)],
    geo_repo: Annotated[GeographyRepository, Depends(get_geography_repository)],
    identity_repo: Annotated[IdentityRepository, Depends(get_identity_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AtlasService:
    return AtlasService(
        atlas_repo=atlas_repo,
        geo_repo=geo_repo,
        identity_repo=identity_repo,
        settings=settings,
    )


@router.get(
    "/atlas/years",
    response_model=AtlasYearsResponseDTO,
    tags=["Atlas"],
    summary="List available years (2010–present), national totals, and epidemic milestones",
)
async def get_atlas_years(
    service: Annotated[AtlasService, Depends(get_atlas_service)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> AtlasYearsResponseDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.get_years_overview(locale=locale)


@router.get(
    "/atlas/cases",
    response_model=AtlasCasesResponseDTO,
    tags=["Atlas"],
    summary="Get district dengue counts, rates per 100,000, deaths, and ranks for a year",
)
async def get_atlas_cases(
    service: Annotated[AtlasService, Depends(get_atlas_service)],
    year: Annotated[int, Query(ge=2010, le=2100)] = 2026,
    metric: Annotated[AtlasMetric, Query()] = "cases",
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> AtlasCasesResponseDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.get_cases_by_year(year=year, metric=metric, locale=locale)


@router.get(
    "/atlas/districts/{code}",
    response_model=DistrictDetailAtlasDTO,
    tags=["Atlas"],
    summary="Get full 8-block District Detail page data (2010–present)",
)
async def get_atlas_district_detail(
    code: str,
    service: Annotated[AtlasService, Depends(get_atlas_service)],
    from_year: Annotated[int, Query(ge=2010, le=2100)] = 2010,
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> DistrictDetailAtlasDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.get_district_detail(
        district_code=code, from_year=from_year, locale=locale
    )


@router.get(
    "/atlas/compare",
    response_model=AtlasCompareResponseDTO,
    tags=["Atlas"],
    summary="Compare 2 to 3 districts side-by-side (trends, rates per 100k, seasonality)",
)
async def compare_atlas_districts(
    service: Annotated[AtlasService, Depends(get_atlas_service)],
    codes: Annotated[str, Query(description="2 or 3 comma-separated district codes")],
    from_year: Annotated[int, Query(ge=2010, le=2100)] = 2010,
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> AtlasCompareResponseDTO:
    locale = _resolve_locale(lang, accept_language)
    code_list = [item.strip() for item in codes.split(",") if item.strip()]
    return await service.compare_districts(
        codes=code_list, from_year=from_year, locale=locale
    )


@router.get(
    "/atlas/export.csv",
    tags=["Atlas"],
    summary="Download formula-sanitized CSV of historical district dengue cases",
)
async def export_atlas_csv(
    service: Annotated[AtlasService, Depends(get_atlas_service)],
    year: Annotated[int | None, Query(ge=2010, le=2100)] = None,
    codes: Annotated[str | None, Query()] = None,
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> Response:
    locale = _resolve_locale(lang, accept_language)
    code_list = [item.strip() for item in codes.split(",") if item.strip()] if codes else None
    csv_body = await service.export_cases_csv(year=year, codes=code_list, locale=locale)
    filename = f"dengue-watch-sri-lanka-{year or '2010-2026'}.csv"
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/admin/ingest/cases",
    response_model=CsvIngestionResultDTO,
    tags=["Admin & Ingestion"],
    summary="Auditable CSV ingestion for monthly dengue cases (ndcu_analyst / sys_admin)",
)
async def ingest_cases_csv(
    payload: CsvIngestionRequestDTO,
    request: Request,
    actor: Annotated[
        AuthenticatedActor,
        Depends(require_roles(UserRole.NDCU_ANALYST, UserRole.SYS_ADMIN)),
    ],
    service: Annotated[AtlasService, Depends(get_atlas_service)],
) -> CsvIngestionResultDTO:
    client_ip = request.client.host if request.client else None
    request_id = getattr(request.state, "request_id", None)
    return await service.ingest_cases_csv(
        payload=payload,
        actor=actor,
        client_ip=client_ip,
        request_id=str(request_id) if request_id else None,
    )
