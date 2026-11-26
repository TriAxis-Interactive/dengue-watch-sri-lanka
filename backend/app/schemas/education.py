from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.education import ContentStatus, ContentTrack
from app.schemas.geography import SupportedLocale


class ClinicalAttributionDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewer_name: str | None
    reviewer_org: str | None
    version: int
    approved_on: datetime | None
    next_review_due: datetime | None
    is_review_expired: bool


class LessonCardDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str
    track: ContentTrack
    order_index: int
    status: ContentStatus
    title: str
    summary: str
    body_points: list[str]
    attribution: ClinicalAttributionDTO


class MythFactCardDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    statement: str
    verdict: Literal["myth", "fact"]
    explanation: str


class MosquitoSpeciesDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    species: str
    role_in_sri_lanka: str
    how_to_recognise: str
    is_dengue_vector: bool


class FixCardDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fix_key: str
    category: str
    examples: str
    action_fix: str


class QuizQuestionPublicDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    prompt: str
    options: list[str]


class QuizDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quiz_id: str
    track: ContentTrack
    title: str
    questions: list[QuizQuestionPublicDTO]


class EducationHubResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locale: SupportedLocale
    medical_disclaimer: str
    emergency_number: str = "1990"
    track_a_lessons: list[LessonCardDTO]
    track_b_lessons: list[LessonCardDTO]
    species_guide: list[MosquitoSpeciesDTO]
    myth_fact_cards: list[MythFactCardDTO]
    fix_cards: list[FixCardDTO]
    quizzes: list[QuizDTO]


class QuizAttemptRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lang: SupportedLocale = "en"
    answers: dict[str, int]


class QuizQuestionResultDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    selected_index: int | None
    correct_index: int
    is_correct: bool
    explanation: str


class QuizAttemptResultDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attempt_id: str
    quiz_id: str
    score: int
    total_questions: int
    percentage: float
    results: list[QuizQuestionResultDTO]


class TranslationSuggestionRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_slug: str = Field(..., min_length=2, max_length=96)
    lang: SupportedLocale
    suggested_text: str = Field(..., min_length=5, max_length=2000)
    note: str | None = Field(default=None, max_length=400)


class TranslationSuggestionResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    content_slug: str
    lang: SupportedLocale
    status: str
    created_at: datetime


class CareFacilityDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    district_code: str
    contact_type: str
    name: str
    phone: str
    address: str
    distance_km: float | None = None
    lat: float | None = None
    lng: float | None = None


class CareFinderResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    disclaimer: str
    emergency_ambulance: str = "1990"
    facilities: list[CareFacilityDTO]


class CreateDraftContentDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(..., pattern=r"^[a-z0-9\-]{3,96}$")
    track: ContentTrack
    order_index: int = Field(default=10, ge=0, le=999)
    title_en: str = Field(..., min_length=3, max_length=200)
    title_si: str = Field(..., min_length=3, max_length=200)
    title_ta: str = Field(..., min_length=3, max_length=200)
    summary_en: str = Field(..., min_length=5, max_length=400)
    summary_si: str = Field(..., min_length=5, max_length=400)
    summary_ta: str = Field(..., min_length=5, max_length=400)
    points_en: list[str] = Field(..., min_length=1)
    points_si: list[str] = Field(..., min_length=1)
    points_ta: list[str] = Field(..., min_length=1)


class ContentWorkflowUpdateDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_status: ContentStatus
    clinical_reviewer_name: str | None = Field(default=None, min_length=3, max_length=140)
    clinical_reviewer_org: str | None = Field(default=None, min_length=2, max_length=160)
    review_valid_days: int = Field(default=365, ge=30, le=730)
