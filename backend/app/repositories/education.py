from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from app.models.education import ContentStatus
from app.services.education_seed import ContentRecord, build_seed_content_items


@dataclass(frozen=True, slots=True)
class QuizAttemptRecord:
    id: str
    quiz_id: str
    lang: str
    score: int
    total_questions: int
    user_id: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class TranslationSuggestionRecord:
    id: str
    content_slug: str
    lang: str
    suggested_text: str
    note: str | None
    status: str
    created_at: datetime


class EducationRepository(Protocol):
    async def list_content_items(
        self, *, published_only: bool = True
    ) -> list[ContentRecord]: ...

    async def get_content_by_slug(self, slug: str) -> ContentRecord | None: ...

    async def save_content_item(self, item: ContentRecord) -> ContentRecord: ...

    async def record_quiz_attempt(
        self,
        *,
        quiz_id: str,
        lang: str,
        score: int,
        total_questions: int,
        user_id: str | None,
    ) -> QuizAttemptRecord: ...

    async def create_suggestion(
        self,
        *,
        content_slug: str,
        lang: str,
        suggested_text: str,
        note: str | None,
    ) -> TranslationSuggestionRecord: ...


class InMemoryEducationRepository:
    def __init__(self) -> None:
        self._items: dict[str, ContentRecord] = {
            item.slug: item for item in build_seed_content_items()
        }
        self._attempts: list[QuizAttemptRecord] = []
        self._suggestions: list[TranslationSuggestionRecord] = []

    async def list_content_items(
        self, *, published_only: bool = True
    ) -> list[ContentRecord]:
        items = list(self._items.values())
        if published_only:
            items = [i for i in items if i.status == ContentStatus.PUBLISHED]
        items.sort(key=lambda i: (i.track.value, i.order_index, i.slug))
        return items

    async def get_content_by_slug(self, slug: str) -> ContentRecord | None:
        return self._items.get(slug.strip().lower())

    async def save_content_item(self, item: ContentRecord) -> ContentRecord:
        self._items[item.slug] = item
        return item

    async def record_quiz_attempt(
        self,
        *,
        quiz_id: str,
        lang: str,
        score: int,
        total_questions: int,
        user_id: str | None,
    ) -> QuizAttemptRecord:
        rec = QuizAttemptRecord(
            id=str(uuid.uuid4()),
            quiz_id=quiz_id,
            lang=lang,
            score=score,
            total_questions=total_questions,
            user_id=user_id,
            created_at=datetime.now(UTC),
        )
        self._attempts.append(rec)
        return rec

    async def create_suggestion(
        self,
        *,
        content_slug: str,
        lang: str,
        suggested_text: str,
        note: str | None,
    ) -> TranslationSuggestionRecord:
        rec = TranslationSuggestionRecord(
            id=str(uuid.uuid4()),
            content_slug=content_slug,
            lang=lang,
            suggested_text=suggested_text,
            note=note,
            status="open",
            created_at=datetime.now(UTC),
        )
        self._suggestions.append(rec)
        return rec
