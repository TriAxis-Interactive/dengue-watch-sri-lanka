from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from fastapi import status

from app.core.config import Settings
from app.core.errors import AppError
from app.core.rbac import AuthenticatedActor
from app.core.security import hash_ip
from app.models.education import ContentStatus, ContentTrack
from app.repositories.atlas import AtlasRepository
from app.repositories.education import EducationRepository
from app.repositories.identity import IdentityRepository
from app.schemas.education import (
    CareFacilityDTO,
    CareFinderResponseDTO,
    ClinicalAttributionDTO,
    ContentWorkflowUpdateDTO,
    CreateDraftContentDTO,
    EducationHubResponseDTO,
    FixCardDTO,
    LessonCardDTO,
    MosquitoSpeciesDTO,
    MythFactCardDTO,
    QuizAttemptRequestDTO,
    QuizAttemptResultDTO,
    QuizDTO,
    QuizQuestionPublicDTO,
    QuizQuestionResultDTO,
    TranslationSuggestionRequestDTO,
    TranslationSuggestionResponseDTO,
)
from app.schemas.geography import SupportedLocale
from app.services.atlas_seed import build_seed_contacts
from app.services.education_seed import (
    FIX_CARDS_SEED,
    MEDICAL_DISCLAIMERS,
    MYTH_FACT_SEED,
    QUIZZES_SEED,
    SPECIES_SEED,
    ContentRecord,
    LocalizedLessonText,
)

# Strict Clinical Governance State Transitions
_ALLOWED_TRANSITIONS: dict[ContentStatus, frozenset[ContentStatus]] = {
    ContentStatus.DRAFT: frozenset({ContentStatus.IN_REVIEW, ContentStatus.ARCHIVED}),
    ContentStatus.IN_REVIEW: frozenset({ContentStatus.APPROVED, ContentStatus.DRAFT}),
    ContentStatus.APPROVED: frozenset({ContentStatus.PUBLISHED, ContentStatus.IN_REVIEW}),
    ContentStatus.PUBLISHED: frozenset({ContentStatus.ARCHIVED, ContentStatus.IN_REVIEW}),
    ContentStatus.ARCHIVED: frozenset({ContentStatus.DRAFT}),
}


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    return round(2 * r * math.asin(math.sqrt(a)), 1)


def _localized(en: str, si: str, ta: str, locale: SupportedLocale) -> str:
    if locale == "si":
        return si
    if locale == "ta":
        return ta
    return en


class EducationService:
    def __init__(
        self,
        *,
        education_repo: EducationRepository,
        atlas_repo: AtlasRepository,
        identity_repo: IdentityRepository,
        settings: Settings,
    ) -> None:
        self._edu = education_repo
        self._atlas = atlas_repo
        self._identity = identity_repo
        self._settings = settings

    @staticmethod
    def _to_lesson_dto(item: ContentRecord, locale: SupportedLocale) -> LessonCardDTO:
        tr = item.translations.get(locale) or item.translations["en"]
        now = datetime.now(UTC)
        expired = bool(item.next_review_due and item.next_review_due < now)
        return LessonCardDTO(
            slug=item.slug,
            track=item.track,
            order_index=item.order_index,
            status=item.status,
            title=tr.title,
            summary=tr.summary,
            body_points=list(tr.points),
            attribution=ClinicalAttributionDTO(
                reviewer_name=item.clinical_reviewer_name,
                reviewer_org=item.clinical_reviewer_org,
                version=item.version,
                approved_on=item.approved_on,
                next_review_due=item.next_review_due,
                is_review_expired=expired,
            ),
        )

    async def get_public_hub(self, *, locale: SupportedLocale = "en") -> EducationHubResponseDTO:
        # Strict clinical governance: ONLY published items appear publicly
        published = await self._edu.list_content_items(published_only=True)
        track_a = [
            self._to_lesson_dto(i, locale)
            for i in published
            if i.track == ContentTrack.MOSQUITO_PREVENTION
        ]
        track_b = [
            self._to_lesson_dto(i, locale)
            for i in published
            if i.track == ContentTrack.DENGUE_ILLNESS
        ]

        species = [
            MosquitoSpeciesDTO(
                species=s.species,
                role_in_sri_lanka=s.role[locale],
                how_to_recognise=s.recognise[locale],
                is_dengue_vector=s.is_dengue_vector,
            )
            for s in SPECIES_SEED
        ]
        myths = [
            MythFactCardDTO(
                id=m.id,
                statement=m.statement[locale],
                verdict=m.verdict,
                explanation=m.explanation[locale],
            )
            for m in MYTH_FACT_SEED
        ]
        fix_cards = [
            FixCardDTO(
                fix_key=f.fix_key,
                category=f.category[locale],
                examples=f.examples[locale],
                action_fix=f.action_fix[locale],
            )
            for f in FIX_CARDS_SEED
        ]
        quizzes = [
            QuizDTO(
                quiz_id=q.quiz_id,
                track=q.track,
                title=q.title[locale],
                questions=[
                    QuizQuestionPublicDTO(
                        question_id=qq.question_id,
                        prompt=qq.prompt[locale],
                        options=list(qq.options[locale]),
                    )
                    for qq in q.questions
                ],
            )
            for q in QUIZZES_SEED
        ]

        return EducationHubResponseDTO(
            locale=locale,
            medical_disclaimer=MEDICAL_DISCLAIMERS[locale],
            track_a_lessons=track_a,
            track_b_lessons=track_b,
            species_guide=species,
            myth_fact_cards=myths,
            fix_cards=fix_cards,
            quizzes=quizzes,
        )

    async def get_published_item(
        self, *, slug: str, locale: SupportedLocale = "en"
    ) -> LessonCardDTO:
        item = await self._edu.get_content_by_slug(slug)
        if item is None or item.status != ContentStatus.PUBLISHED:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                title="Content Not Found",
                detail="This educational lesson is not available.",
                error_type="https://denguewatch.lk/errors/content-not-found",
            )
        return self._to_lesson_dto(item, locale)

    async def grade_quiz_attempt(
        self,
        *,
        quiz_id: str,
        payload: QuizAttemptRequestDTO,
        user_id: str | None = None,
    ) -> QuizAttemptResultDTO:
        quiz = next((q for q in QUIZZES_SEED if q.quiz_id == quiz_id), None)
        if quiz is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                title="Quiz Not Found",
                detail=f"Quiz '{quiz_id}' does not exist.",
                error_type="https://denguewatch.lk/errors/quiz-not-found",
            )

        results: list[QuizQuestionResultDTO] = []
        score = 0
        for q in quiz.questions:
            selected = payload.answers.get(q.question_id)
            is_correct = selected == q.correct_index
            if is_correct:
                score += 1
            results.append(
                QuizQuestionResultDTO(
                    question_id=q.question_id,
                    selected_index=selected,
                    correct_index=q.correct_index,
                    is_correct=is_correct,
                    explanation=q.explanation[payload.lang],
                )
            )

        total = len(quiz.questions)
        rec = await self._edu.record_quiz_attempt(
            quiz_id=quiz_id,
            lang=payload.lang,
            score=score,
            total_questions=total,
            user_id=user_id,
        )
        return QuizAttemptResultDTO(
            attempt_id=rec.id,
            quiz_id=quiz_id,
            score=score,
            total_questions=total,
            percentage=round((score / total) * 100.0, 1) if total > 0 else 0.0,
            results=results,
        )

    async def submit_translation_suggestion(
        self, payload: TranslationSuggestionRequestDTO
    ) -> TranslationSuggestionResponseDTO:
        rec = await self._edu.create_suggestion(
            content_slug=payload.content_slug,
            lang=payload.lang,
            suggested_text=payload.suggested_text.strip(),
            note=payload.note.strip() if payload.note else None,
        )
        return TranslationSuggestionResponseDTO(
            id=rec.id,
            content_slug=rec.content_slug,
            lang=payload.lang,
            status=rec.status,
            created_at=rec.created_at,
        )

    async def find_nearest_care(
        self,
        *,
        lat: float | None,
        lng: float | None,
        district_code: str | None,
        locale: SupportedLocale = "en",
    ) -> CareFinderResponseDTO:
        if district_code:
            raw_contacts = await self._atlas.list_contacts(district_code.upper())
        else:
            raw_contacts = build_seed_contacts()

        facilities: list[CareFacilityDTO] = []
        for c in raw_contacts:
            dist: float | None = None
            if lat is not None and lng is not None and c.lat is not None and c.lng is not None:
                dist = _haversine_km(lat, lng, c.lat, c.lng)
            facilities.append(
                CareFacilityDTO(
                    district_code=c.district_code,
                    contact_type=c.contact_type,
                    name=_localized(c.name_en, c.name_si, c.name_ta, locale),
                    phone=c.phone,
                    address=_localized(c.address_en, c.address_si, c.address_ta, locale),
                    distance_km=dist,
                    lat=c.lat,
                    lng=c.lng,
                )
            )

        if lat is not None and lng is not None:
            facilities.sort(key=lambda f: (f.distance_km is None, f.distance_km or 99999.0))
        else:
            facilities.sort(key=lambda f: (f.contact_type != "hospital", f.district_code))

        return CareFinderResponseDTO(
            disclaimer=MEDICAL_DISCLAIMERS[locale],
            facilities=facilities[:6],
        )

    async def list_all_admin_content(
        self, *, locale: SupportedLocale = "en"
    ) -> list[LessonCardDTO]:
        items = await self._edu.list_content_items(published_only=False)
        return [self._to_lesson_dto(i, locale) for i in items]

    async def create_draft_content(
        self,
        *,
        payload: CreateDraftContentDTO,
        actor: AuthenticatedActor,
        client_ip: str | None,
        request_id: str | None,
    ) -> LessonCardDTO:
        existing = await self._edu.get_content_by_slug(payload.slug)
        if existing is not None:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                title="Content Slug Exists",
                detail=f"Content slug '{payload.slug}' already exists.",
                error_type="https://denguewatch.lk/errors/content-exists",
            )

        item = ContentRecord(
            slug=payload.slug,
            track=payload.track,
            order_index=payload.order_index,
            version=1,
            status=ContentStatus.DRAFT,
            clinical_reviewer_name=None,
            clinical_reviewer_org=None,
            approved_on=None,
            next_review_due=None,
            translations={
                "en": LocalizedLessonText(
                    payload.title_en, payload.summary_en, list(payload.points_en)
                ),
                "si": LocalizedLessonText(
                    payload.title_si, payload.summary_si, list(payload.points_si)
                ),
                "ta": LocalizedLessonText(
                    payload.title_ta, payload.summary_ta, list(payload.points_ta)
                ),
            },
        )
        await self._edu.save_content_item(item)
        await self._identity.append_audit_log(
            actor_id=actor.user_id,
            actor_role=actor.role.value,
            action="education.content.draft_created",
            resource_type="content_item",
            resource_id=item.slug,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
        )
        return self._to_lesson_dto(item, "en")

    async def transition_content_workflow(
        self,
        *,
        slug: str,
        payload: ContentWorkflowUpdateDTO,
        actor: AuthenticatedActor,
        client_ip: str | None,
        request_id: str | None,
    ) -> LessonCardDTO:
        item = await self._edu.get_content_by_slug(slug)
        if item is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                title="Content Not Found",
                detail=f"Content '{slug}' does not exist.",
                error_type="https://denguewatch.lk/errors/content-not-found",
            )

        allowed = _ALLOWED_TRANSITIONS.get(item.status, frozenset())
        if payload.target_status not in allowed:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                title="Invalid Clinical Workflow Transition",
                detail=(
                    f"Cannot transition from '{item.status.value}' to "
                    f"'{payload.target_status.value}'. Follow draft -> in_review -> "
                    "approved -> published."
                ),
                error_type="https://denguewatch.lk/errors/invalid-workflow-transition",
            )

        if payload.target_status == ContentStatus.APPROVED:
            if not payload.clinical_reviewer_name or not payload.clinical_reviewer_org:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    title="Clinician Reviewer Required",
                    detail=(
                        "Approving health content requires both clinical_reviewer_name "
                        "and clinical_reviewer_org."
                    ),
                    error_type="https://denguewatch.lk/errors/reviewer-required",
                )
            now = datetime.now(UTC)
            item.clinical_reviewer_name = payload.clinical_reviewer_name.strip()
            item.clinical_reviewer_org = payload.clinical_reviewer_org.strip()
            item.approved_on = now
            item.next_review_due = now + timedelta(days=payload.review_valid_days)

        if payload.target_status == ContentStatus.PUBLISHED and (
            not item.clinical_reviewer_name or item.approved_on is None
        ):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                title="Unapproved Content Cannot Be Published",
                detail="Clinical review approval is mandatory before publishing.",
                error_type="https://denguewatch.lk/errors/unapproved-publish-blocked",
            )

        old_status = item.status.value
        item.status = payload.target_status
        await self._edu.save_content_item(item)

        await self._identity.append_audit_log(
            actor_id=actor.user_id,
            actor_role=actor.role.value,
            action="education.content.workflow_updated",
            resource_type="content_item",
            resource_id=item.slug,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={
                "from": old_status,
                "to": item.status.value,
                "reviewer": item.clinical_reviewer_name,
            },
        )
        return self._to_lesson_dto(item, "en")
