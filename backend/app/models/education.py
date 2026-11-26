from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ContentTrack(StrEnum):
    MOSQUITO_PREVENTION = "mosquito_prevention"
    DENGUE_ILLNESS = "dengue_illness"
    MYTH_FACT = "myth_fact"
    FIX_CARD = "fix_card"


class ContentStatus(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ContentItem(Base):
    """Clinician-governed educational content item with mandatory review expiry."""

    __tablename__ = "content_items"
    __table_args__ = (
        CheckConstraint("version >= 1", name="ck_content_items_version_positive"),
        CheckConstraint(
            "status != 'published' OR "
            "(clinical_reviewer_name IS NOT NULL AND approved_on IS NOT NULL)",
            name="ck_content_items_published_requires_reviewer",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    slug: Mapped[str] = mapped_column(String(96), unique=True, nullable=False, index=True)
    track: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=ContentStatus.DRAFT.value, index=True
    )
    clinical_reviewer_name: Mapped[str | None] = mapped_column(String(140), nullable=True)
    clinical_reviewer_org: Mapped[str | None] = mapped_column(String(160), nullable=True)
    approved_on: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_review_due: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    translations: Mapped[list[ContentTranslation]] = relationship(back_populates="content_item")


class ContentTranslation(Base):
    __tablename__ = "content_translations"
    __table_args__ = (
        UniqueConstraint("content_item_id", "lang", name="uq_content_translations_item_lang"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    content_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lang: Mapped[str] = mapped_column(String(8), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(String(400), nullable=False)
    body_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    translator_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    native_reviewed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)

    content_item: Mapped[ContentItem] = relationship(back_populates="translations")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    quiz_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    lang: Mapped[str] = mapped_column(String(8), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TranslationSuggestion(Base):
    __tablename__ = "translation_suggestions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    content_slug: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    lang: Mapped[str] = mapped_column(String(8), nullable=False)
    suggested_text: Mapped[str] = mapped_column(Text, nullable=False)
    note: Mapped[str | None] = mapped_column(String(400), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
