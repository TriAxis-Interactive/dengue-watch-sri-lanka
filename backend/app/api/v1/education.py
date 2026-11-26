from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request

from app.api.v1.atlas import get_atlas_repository
from app.api.v1.auth import get_identity_repository
from app.api.v1.geography import _resolve_locale
from app.core.config import Settings, get_settings
from app.core.rbac import AuthenticatedActor, require_roles
from app.models.identity import UserRole
from app.repositories.atlas import AtlasRepository
from app.repositories.education import EducationRepository, InMemoryEducationRepository
from app.repositories.identity import IdentityRepository
from app.schemas.education import (
    CareFinderResponseDTO,
    ContentWorkflowUpdateDTO,
    CreateDraftContentDTO,
    EducationHubResponseDTO,
    LessonCardDTO,
    QuizAttemptRequestDTO,
    QuizAttemptResultDTO,
    TranslationSuggestionRequestDTO,
    TranslationSuggestionResponseDTO,
)
from app.schemas.geography import SupportedLocale
from app.services.education import EducationService

router = APIRouter()


@lru_cache(maxsize=1)
def get_education_repository() -> EducationRepository:
    return InMemoryEducationRepository()


def get_education_service(
    edu_repo: Annotated[EducationRepository, Depends(get_education_repository)],
    atlas_repo: Annotated[AtlasRepository, Depends(get_atlas_repository)],
    identity_repo: Annotated[IdentityRepository, Depends(get_identity_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> EducationService:
    return EducationService(
        education_repo=edu_repo,
        atlas_repo=atlas_repo,
        identity_repo=identity_repo,
        settings=settings,
    )


@router.get(
    "/education/hub",
    response_model=EducationHubResponseDTO,
    tags=["Education"],
    summary="Get published trilingual Track A & B lessons, species, myths, fix cards, and quizzes",
)
async def get_education_hub(
    service: Annotated[EducationService, Depends(get_education_service)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> EducationHubResponseDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.get_public_hub(locale=locale)


@router.get(
    "/education/items/{slug}",
    response_model=LessonCardDTO,
    tags=["Education"],
    summary="Get a single published educational lesson with clinician review attribution",
)
async def get_education_item(
    slug: str,
    service: Annotated[EducationService, Depends(get_education_service)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> LessonCardDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.get_published_item(slug=slug, locale=locale)


@router.post(
    "/education/quizzes/{quiz_id}/attempt",
    response_model=QuizAttemptResultDTO,
    tags=["Education"],
    summary="Submit and grade an education quiz attempt",
)
async def submit_quiz_attempt(
    quiz_id: str,
    payload: QuizAttemptRequestDTO,
    service: Annotated[EducationService, Depends(get_education_service)],
) -> QuizAttemptResultDTO:
    return await service.grade_quiz_attempt(quiz_id=quiz_id, payload=payload)


@router.post(
    "/education/suggestions",
    response_model=TranslationSuggestionResponseDTO,
    tags=["Education"],
    summary="Submit an in-app Sinhala/Tamil/English translation or content correction",
)
async def submit_suggestion(
    payload: TranslationSuggestionRequestDTO,
    service: Annotated[EducationService, Depends(get_education_service)],
) -> TranslationSuggestionResponseDTO:
    return await service.submit_translation_suggestion(payload)


@router.get(
    "/education/care-finder",
    response_model=CareFinderResponseDTO,
    tags=["Education"],
    summary="Deterministic nearest hospital / RDHS care finder (non-diagnosis)",
)
async def care_finder(
    service: Annotated[EducationService, Depends(get_education_service)],
    lat: Annotated[float | None, Query(ge=-90.0, le=90.0)] = None,
    lng: Annotated[float | None, Query(ge=-180.0, le=180.0)] = None,
    district_code: Annotated[str | None, Query()] = None,
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> CareFinderResponseDTO:
    locale = _resolve_locale(lang, accept_language)
    return await service.find_nearest_care(
        lat=lat, lng=lng, district_code=district_code, locale=locale
    )


@router.get(
    "/admin/content",
    response_model=list[LessonCardDTO],
    tags=["Clinical CMS"],
    summary="List all content items including draft/in_review with review expiry flags",
)
async def admin_list_content(
    _actor: Annotated[
        AuthenticatedActor,
        Depends(require_roles(UserRole.NDCU_ANALYST, UserRole.SYS_ADMIN)),
    ],
    service: Annotated[EducationService, Depends(get_education_service)],
    lang: Annotated[SupportedLocale | None, Query()] = None,
    accept_language: Annotated[str | None, Header()] = None,
) -> list[LessonCardDTO]:
    locale = _resolve_locale(lang, accept_language)
    return await service.list_all_admin_content(locale=locale)


@router.post(
    "/admin/content",
    response_model=LessonCardDTO,
    tags=["Clinical CMS"],
    summary="Create a new trilingual clinical draft (cannot publish without clinician review)",
)
async def admin_create_draft(
    payload: CreateDraftContentDTO,
    request: Request,
    actor: Annotated[
        AuthenticatedActor,
        Depends(require_roles(UserRole.NDCU_ANALYST, UserRole.SYS_ADMIN)),
    ],
    service: Annotated[EducationService, Depends(get_education_service)],
) -> LessonCardDTO:
    client_ip = request.client.host if request.client else None
    request_id = getattr(request.state, "request_id", None)
    return await service.create_draft_content(
        payload=payload,
        actor=actor,
        client_ip=client_ip,
        request_id=str(request_id) if request_id else None,
    )


@router.patch(
    "/admin/content/{slug}/workflow",
    response_model=LessonCardDTO,
    tags=["Clinical CMS"],
    summary="Advance clinical content workflow (draft -> in_review -> approved -> published)",
)
async def admin_update_workflow(
    slug: str,
    payload: ContentWorkflowUpdateDTO,
    request: Request,
    actor: Annotated[
        AuthenticatedActor,
        Depends(require_roles(UserRole.NDCU_ANALYST, UserRole.SYS_ADMIN)),
    ],
    service: Annotated[EducationService, Depends(get_education_service)],
) -> LessonCardDTO:
    client_ip = request.client.host if request.client else None
    request_id = getattr(request.state, "request_id", None)
    return await service.transition_content_workflow(
        slug=slug,
        payload=payload,
        actor=actor,
        client_ip=client_ip,
        request_id=str(request_id) if request_id else None,
    )
