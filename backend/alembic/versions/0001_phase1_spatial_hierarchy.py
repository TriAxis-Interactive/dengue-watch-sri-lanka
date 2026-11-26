"""Phase 1: Create PostGIS spatial hierarchy (districts, moh_areas, gn_divisions)

Revision ID: 0001_phase1_spatial
Revises: None
Create Date: 2026-11-26 23:15:00
"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op

revision: str = "0001_phase1_spatial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "districts",
        sa.Column("code", sa.String(length=16), primary_key=True),
        sa.Column("province_code", sa.String(length=16), nullable=False),
        sa.Column("province_name_en", sa.String(length=120), nullable=False),
        sa.Column("province_name_si", sa.String(length=120), nullable=False),
        sa.Column("province_name_ta", sa.String(length=120), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_si", sa.String(length=120), nullable=False),
        sa.Column("name_ta", sa.String(length=120), nullable=False),
        sa.Column("population", sa.Integer(), nullable=False),
        sa.Column("area_km2", sa.Float(), nullable=False),
        sa.Column("urban_share_pct", sa.Float(), nullable=False),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "centroid",
            geoalchemy2.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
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
        sa.CheckConstraint("population >= 0", name="ck_districts_population_non_negative"),
        sa.CheckConstraint("area_km2 > 0", name="ck_districts_area_positive"),
        sa.CheckConstraint(
            "urban_share_pct >= 0 AND urban_share_pct <= 100",
            name="ck_districts_urban_share_range",
        ),
        sa.CheckConstraint("ST_IsValid(geom)", name="ck_districts_geom_valid"),
        sa.CheckConstraint("ST_SRID(geom) = 4326", name="ck_districts_geom_srid"),
    )
    op.create_index("ix_districts_province_code", "districts", ["province_code"])
    op.create_index("ix_districts_geom", "districts", ["geom"], postgresql_using="gist")
    op.create_index("ix_districts_centroid", "districts", ["centroid"], postgresql_using="gist")

    op.create_table(
        "moh_areas",
        sa.Column("code", sa.String(length=32), primary_key=True),
        sa.Column(
            "district_code",
            sa.String(length=16),
            sa.ForeignKey("districts.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name_en", sa.String(length=140), nullable=False),
        sa.Column("name_si", sa.String(length=140), nullable=False),
        sa.Column("name_ta", sa.String(length=140), nullable=False),
        sa.Column("is_cmc", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("population", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "centroid",
            geoalchemy2.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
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
        sa.CheckConstraint("population >= 0", name="ck_moh_areas_population_non_negative"),
        sa.CheckConstraint("ST_IsValid(geom)", name="ck_moh_areas_geom_valid"),
        sa.CheckConstraint("ST_SRID(geom) = 4326", name="ck_moh_areas_geom_srid"),
    )
    op.create_index("ix_moh_areas_district_code", "moh_areas", ["district_code"])
    op.create_index("ix_moh_areas_geom", "moh_areas", ["geom"], postgresql_using="gist")
    op.create_index("ix_moh_areas_centroid", "moh_areas", ["centroid"], postgresql_using="gist")

    op.create_table(
        "gn_divisions",
        sa.Column("code", sa.String(length=32), primary_key=True),
        sa.Column(
            "moh_code",
            sa.String(length=32),
            sa.ForeignKey("moh_areas.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "district_code",
            sa.String(length=16),
            sa.ForeignKey("districts.code", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name_en", sa.String(length=140), nullable=False),
        sa.Column("name_si", sa.String(length=140), nullable=False),
        sa.Column("name_ta", sa.String(length=140), nullable=False),
        sa.Column("population", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "geom",
            geoalchemy2.Geometry(geometry_type="MULTIPOLYGON", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "centroid",
            geoalchemy2.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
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
        sa.CheckConstraint("population >= 0", name="ck_gn_divisions_population_non_negative"),
        sa.CheckConstraint("ST_IsValid(geom)", name="ck_gn_divisions_geom_valid"),
        sa.CheckConstraint("ST_SRID(geom) = 4326", name="ck_gn_divisions_geom_srid"),
    )
    op.create_index("ix_gn_divisions_moh_code", "gn_divisions", ["moh_code"])
    op.create_index("ix_gn_divisions_district_code", "gn_divisions", ["district_code"])
    op.create_index("ix_gn_divisions_geom", "gn_divisions", ["geom"], postgresql_using="gist")
    op.create_index(
        "ix_gn_divisions_centroid", "gn_divisions", ["centroid"], postgresql_using="gist"
    )


def downgrade() -> None:
    op.drop_table("gn_divisions")
    op.drop_table("moh_areas")
    op.drop_table("districts")
