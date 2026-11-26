from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DengueCaseRecord(Base):
    """Epidemiology case counts by district or MOH area.

    CRITICAL INVARIANT: `cases` and `deaths` are nullable. SQL NULL represents
    "No data" (e.g., 2010-2012 missing months) and MUST NEVER be coerced to 0.
    """

    __tablename__ = "dengue_cases"
    __table_args__ = (
        UniqueConstraint(
            "area_level", "area_code", "year", "month", name="uq_dengue_cases_area_period"
        ),
        CheckConstraint("area_level IN ('district', 'moh')", name="ck_dengue_cases_area_level"),
        CheckConstraint("year >= 2010 AND year <= 2100", name="ck_dengue_cases_year"),
        CheckConstraint(
            "month IS NULL OR (month >= 1 AND month <= 12)", name="ck_dengue_cases_month"
        ),
        CheckConstraint(
            "epi_week IS NULL OR (epi_week >= 1 AND epi_week <= 53)",
            name="ck_dengue_cases_epi_week",
        ),
        CheckConstraint("cases IS NULL OR cases >= 0", name="ck_dengue_cases_non_negative"),
        CheckConstraint("deaths IS NULL OR deaths >= 0", name="ck_dengue_deaths_non_negative"),
        Index("ix_dengue_cases_level_year", "area_level", "year"),
        Index("ix_dengue_cases_area_year", "area_code", "year"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    area_level: Mapped[str] = mapped_column(String(16), nullable=False)
    area_code: Mapped[str] = mapped_column(String(32), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    epi_week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cases: Mapped[int | None] = mapped_column(Integer, nullable=True)
    deaths: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    raw_file_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    loaded_on: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ClimateObservation(Base):
    """Monthly rainfall, temperature, and humidity context per district."""

    __tablename__ = "climate_obs"
    __table_args__ = (
        UniqueConstraint("district_code", "year", "month", name="uq_climate_obs_district_period"),
        CheckConstraint("month >= 1 AND month <= 12", name="ck_climate_obs_month"),
        CheckConstraint(
            "rainfall_mm IS NULL OR rainfall_mm >= 0", name="ck_climate_obs_rainfall"
        ),
        CheckConstraint(
            "humidity_pct IS NULL OR (humidity_pct >= 0 AND humidity_pct <= 100)",
            name="ck_climate_obs_humidity",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    district_code: Mapped[str] = mapped_column(
        String(16), ForeignKey("districts.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    rainfall_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    temp_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    loaded_on: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class DistrictContact(Base):
    """RDHS offices, PHI hotlines, hospitals, and MOH clinics per district."""

    __tablename__ = "district_contacts"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    district_code: Mapped[str] = mapped_column(
        String(16), ForeignKey("districts.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    contact_type: Mapped[str] = mapped_column(String(32), nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_si: Mapped[str] = mapped_column(String(160), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    address_en: Mapped[str] = mapped_column(String(240), nullable=False)
    address_si: Mapped[str] = mapped_column(String(240), nullable=False)
    address_ta: Mapped[str] = mapped_column(String(240), nullable=False)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)


class DataIngestionRun(Base):
    """Auditable log of every epidemiology/climate data upload and SHA-256 raw archive."""

    __tablename__ = "data_ingestion_runs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    dataset_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_file_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rows_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_dry_run: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )


class ForecastStub(Base):
    """Reserved Phase 10 Forecasting table (inactive in V1; schema ready for ML plug-in)."""

    __tablename__ = "forecasts"
    __table_args__ = (
        UniqueConstraint(
            "area_code", "target_year", "target_month", "model_version",
            name="uq_forecasts_area_period_model",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    area_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    target_year: Mapped[int] = mapped_column(Integer, nullable=False)
    target_month: Mapped[int] = mapped_column(Integer, nullable=False)
    median: Mapped[float] = mapped_column(Float, nullable=False)
    lower_50: Mapped[float] = mapped_column(Float, nullable=False)
    upper_50: Mapped[float] = mapped_column(Float, nullable=False)
    lower_90: Mapped[float] = mapped_column(Float, nullable=False)
    upper_90: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
