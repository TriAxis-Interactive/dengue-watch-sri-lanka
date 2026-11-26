"""Phase 3: Epidemiology cases, climate observations, district contacts, ingestion runs, forecast stub

Revision ID: 0003_phase3_atlas
Revises: 0002_phase2_identity
Create Date: 2026-11-27 00:18:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_phase3_atlas"
down_revision: str | None = "0002_phase2_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "dengue_cases",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("area_level", sa.String(length=16), nullable=False),
        sa.Column("area_code", sa.String(length=32), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=True),
        sa.Column("epi_week", sa.Integer(), nullable=True),
        sa.Column("cases", sa.Integer(), nullable=True),
        sa.Column("deaths", sa.Integer(), nullable=True),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column("raw_file_key", sa.String(length=255), nullable=True),
        sa.Column(
            "loaded_on",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "area_level", "area_code", "year", "month", name="uq_dengue_cases_area_period"
        ),
        sa.CheckConstraint("area_level IN ('district', 'moh')", name="ck_dengue_cases_area_level"),
        sa.CheckConstraint("year >= 2010 AND year <= 2100", name="ck_dengue_cases_year"),
        sa.CheckConstraint(
            "month IS NULL OR (month >= 1 AND month <= 12)", name="ck_dengue_cases_month"
        ),
        sa.CheckConstraint(
            "epi_week IS NULL OR (epi_week >= 1 AND epi_week <= 53)",
            name="ck_dengue_cases_epi_week",
        ),
        sa.CheckConstraint("cases IS NULL OR cases >= 0", name="ck_dengue_cases_non_negative"),
        sa.CheckConstraint("deaths IS NULL OR deaths >= 0", name="ck_dengue_deaths_non_negative"),
    )
    op.create_index("ix_dengue_cases_level_year", "dengue_cases", ["area_level", "year"])
    op.create_index("ix_dengue_cases_area_year", "dengue_cases", ["area_code", "year"])

    op.create_table(
        "climate_obs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "district_code",
            sa.String(length=16),
            sa.ForeignKey("districts.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("rainfall_mm", sa.Float(), nullable=True),
        sa.Column("temp_c", sa.Float(), nullable=True),
        sa.Column("humidity_pct", sa.Float(), nullable=True),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column(
            "loaded_on",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "district_code", "year", "month", name="uq_climate_obs_district_period"
        ),
        sa.CheckConstraint("month >= 1 AND month <= 12", name="ck_climate_obs_month"),
        sa.CheckConstraint(
            "rainfall_mm IS NULL OR rainfall_mm >= 0", name="ck_climate_obs_rainfall"
        ),
        sa.CheckConstraint(
            "humidity_pct IS NULL OR (humidity_pct >= 0 AND humidity_pct <= 100)",
            name="ck_climate_obs_humidity",
        ),
    )
    op.create_index("ix_climate_obs_district_code", "climate_obs", ["district_code"])

    op.create_table(
        "district_contacts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "district_code",
            sa.String(length=16),
            sa.ForeignKey("districts.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("contact_type", sa.String(length=32), nullable=False),
        sa.Column("name_en", sa.String(length=160), nullable=False),
        sa.Column("name_si", sa.String(length=160), nullable=False),
        sa.Column("name_ta", sa.String(length=160), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=False),
        sa.Column("address_en", sa.String(length=240), nullable=False),
        sa.Column("address_si", sa.String(length=240), nullable=False),
        sa.Column("address_ta", sa.String(length=240), nullable=False),
        sa.Column("lat", sa.Float(), nullable=True),
        sa.Column("lng", sa.Float(), nullable=True),
    )
    op.create_index("ix_district_contacts_district_code", "district_contacts", ["district_code"])

    op.create_table(
        "data_ingestion_runs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("dataset_type", sa.String(length=32), nullable=False),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("raw_file_key", sa.String(length=255), nullable=True),
        sa.Column("rows_processed", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("rows_inserted", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("rows_updated", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("rows_skipped", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_dry_run", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("actor_id", sa.String(length=36), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_data_ingestion_runs_created_at", "data_ingestion_runs", ["created_at"])

    op.create_table(
        "forecasts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("area_code", sa.String(length=32), nullable=False),
        sa.Column("target_year", sa.Integer(), nullable=False),
        sa.Column("target_month", sa.Integer(), nullable=False),
        sa.Column("median", sa.Float(), nullable=False),
        sa.Column("lower_50", sa.Float(), nullable=False),
        sa.Column("upper_50", sa.Float(), nullable=False),
        sa.Column("lower_90", sa.Float(), nullable=False),
        sa.Column("upper_90", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "area_code", "target_year", "target_month", "model_version",
            name="uq_forecasts_area_period_model",
        ),
    )
    op.create_index("ix_forecasts_area_code", "forecasts", ["area_code"])


def downgrade() -> None:
    op.drop_table("forecasts")
    op.drop_table("data_ingestion_runs")
    op.drop_table("district_contacts")
    op.drop_table("climate_obs")
    op.drop_table("dengue_cases")
