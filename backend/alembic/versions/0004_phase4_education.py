"""Phase 4: Clinician-governed Education Hub, quizzes, and translation suggestions

Revision ID: 0004_phase4_education
Revises: 0003_phase3_atlas
Create Date: 2026-11-27 00:35:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_phase4_education"
down_revision: str | None = "0003_phase3_atlas"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "content_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("slug", sa.String(length=96), nullable=False, unique=True),
        sa.Column("track", sa.String(length=32), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="draft"),
        sa.Column("clinical_reviewer_name", sa.String(length=140), nullable=True),
        sa.Column("clinical_reviewer_org", sa.String(length=160), nullable=True),
        sa.Column("approved_on", sa.DateTime(timezone=True), nullable=True),
        sa.Column("next_review_due", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("version >= 1", name="ck_content_items_version_positive"),
        sa.CheckConstraint(
            "status != 'published' OR "
            "(clinical_reviewer_name IS NOT NULL AND approved_on IS NOT NULL)",
            name="ck_content_items_published_requires_reviewer",
        ),
    )
    op.create_index("ix_content_items_slug", "content_items", ["slug"], unique=True)
    op.create_index("ix_content_items_track", "content_items", ["track"])
    op.create_index("ix_content_items_status", "content_items", ["status"])

    op.create_table(
        "content_translations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "content_item_id",
            sa.String(length=36),
            sa.ForeignKey("content_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("lang", sa.String(length=8), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.String(length=400), nullable=False),
        sa.Column("body_markdown", sa.Text(), nullable=False),
        sa.Column("translator_name", sa.String(length=120), nullable=True),
        sa.Column("native_reviewed_by", sa.String(length=120), nullable=True),
        sa.UniqueConstraint("content_item_id", "lang", name="uq_content_translations_item_lang"),
    )
    op.create_index(
        "ix_content_translations_content_item_id", "content_translations", ["content_item_id"]
    )

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("quiz_id", sa.String(length=64), nullable=False),
        sa.Column("lang", sa.String(length=8), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_quiz_attempts_quiz_id", "quiz_attempts", ["quiz_id"])
    op.create_index("ix_quiz_attempts_user_id", "quiz_attempts", ["user_id"])

    op.create_table(
        "translation_suggestions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("content_slug", sa.String(length=96), nullable=False),
        sa.Column("lang", sa.String(length=8), nullable=False),
        sa.Column("suggested_text", sa.Text(), nullable=False),
        sa.Column("note", sa.String(length=400), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="open"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_translation_suggestions_content_slug", "translation_suggestions", ["content_slug"]
    )


def downgrade() -> None:
    op.drop_table("translation_suggestions")
    op.drop_table("quiz_attempts")
    op.drop_table("content_translations")
    op.drop_table("content_items")
