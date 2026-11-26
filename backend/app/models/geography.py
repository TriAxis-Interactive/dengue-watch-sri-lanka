from __future__ import annotations

from datetime import datetime
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class District(Base):
    """Canonical 25 administrative districts of Sri Lanka (ISO 3166-2:LK)."""

    __tablename__ = "districts"
    __table_args__ = (
        CheckConstraint("population >= 0", name="ck_districts_population_non_negative"),
        CheckConstraint("area_km2 > 0", name="ck_districts_area_positive"),
        CheckConstraint(
            "urban_share_pct >= 0 AND urban_share_pct <= 100",
            name="ck_districts_urban_share_range",
        ),
        CheckConstraint("ST_IsValid(geom)", name="ck_districts_geom_valid"),
        CheckConstraint("ST_SRID(geom) = 4326", name="ck_districts_geom_srid"),
        Index("ix_districts_geom", "geom", postgresql_using="gist"),
        Index("ix_districts_centroid", "centroid", postgresql_using="gist"),
    )

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    province_code: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    province_name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    province_name_si: Mapped[str] = mapped_column(String(120), nullable=False)
    province_name_ta: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_si: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(120), nullable=False)
    population: Mapped[int] = mapped_column(Integer, nullable=False)
    area_km2: Mapped[float] = mapped_column(Float, nullable=False)
    urban_share_pct: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=False,
    )
    centroid: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    moh_areas: Mapped[list[MohArea]] = relationship(back_populates="district")


class MohArea(Base):
    """Medical Officer of Health (MOH) divisions (including Colombo Municipal Council)."""

    __tablename__ = "moh_areas"
    __table_args__ = (
        CheckConstraint("population >= 0", name="ck_moh_areas_population_non_negative"),
        CheckConstraint("ST_IsValid(geom)", name="ck_moh_areas_geom_valid"),
        CheckConstraint("ST_SRID(geom) = 4326", name="ck_moh_areas_geom_srid"),
        Index("ix_moh_areas_geom", "geom", postgresql_using="gist"),
        Index("ix_moh_areas_centroid", "centroid", postgresql_using="gist"),
    )

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    district_code: Mapped[str] = mapped_column(
        String(16),
        ForeignKey("districts.code", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name_en: Mapped[str] = mapped_column(String(140), nullable=False)
    name_si: Mapped[str] = mapped_column(String(140), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(140), nullable=False)
    is_cmc: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=False,
    )
    centroid: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    district: Mapped[District] = relationship(back_populates="moh_areas")
    gn_divisions: Mapped[list[GnDivision]] = relationship(back_populates="moh_area")


class GnDivision(Base):
    """Grama Niladhari (GN) divisions used for PHI scoping, routing, and aggregate risk bands."""

    __tablename__ = "gn_divisions"
    __table_args__ = (
        CheckConstraint("population >= 0", name="ck_gn_divisions_population_non_negative"),
        CheckConstraint("ST_IsValid(geom)", name="ck_gn_divisions_geom_valid"),
        CheckConstraint("ST_SRID(geom) = 4326", name="ck_gn_divisions_geom_srid"),
        Index("ix_gn_divisions_geom", "geom", postgresql_using="gist"),
        Index("ix_gn_divisions_centroid", "centroid", postgresql_using="gist"),
    )

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    moh_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("moh_areas.code", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    district_code: Mapped[str] = mapped_column(
        String(16),
        ForeignKey("districts.code", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name_en: Mapped[str] = mapped_column(String(140), nullable=False)
    name_si: Mapped[str] = mapped_column(String(140), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(140), nullable=False)
    population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    geom: Mapped[Any] = mapped_column(
        Geometry(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False),
        nullable=False,
    )
    centroid: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    moh_area: Mapped[MohArea] = relationship(back_populates="gn_divisions")
