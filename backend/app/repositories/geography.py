from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any, Protocol

from sqlalchemy import func, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.geography import District, GnDivision, MohArea
from app.services.geography_seed import DISTRICTS_SEED, GN_DIVISIONS_SEED, MOH_AREAS_SEED
from app.services.spatial_math import point_in_multipolygon


@dataclass(frozen=True, slots=True)
class DistrictRecord:
    code: str
    province_code: str
    province_name_en: str
    province_name_si: str
    province_name_ta: str
    name_en: str
    name_si: str
    name_ta: str
    population: int
    area_km2: float
    urban_share_pct: float
    centroid_lat: float
    centroid_lng: float
    geometry: dict[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class MohRecord:
    code: str
    district_code: str
    name_en: str
    name_si: str
    name_ta: str
    is_cmc: bool
    population: int
    centroid_lat: float
    centroid_lng: float
    geometry: dict[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class GnRecord:
    code: str
    moh_code: str
    district_code: str
    name_en: str
    name_si: str
    name_ta: str
    population: int
    centroid_lat: float
    centroid_lng: float
    geometry: dict[str, Any] | None = None


class GeographyRepository(Protocol):
    async def list_districts(self, *, include_geometry: bool = False) -> list[DistrictRecord]: ...

    async def get_district(self, code: str) -> DistrictRecord | None: ...

    async def list_moh_areas(
        self,
        *,
        district_code: str | None = None,
        include_geometry: bool = False,
    ) -> list[MohRecord]: ...

    async def list_gn_divisions(
        self,
        *,
        moh_code: str | None = None,
        district_code: str | None = None,
        include_geometry: bool = False,
    ) -> list[GnRecord]: ...

    async def resolve_point(
        self, lat: float, lng: float
    ) -> tuple[DistrictRecord | None, MohRecord | None, GnRecord | None]: ...


class InMemoryGeographyRepository:
    """Deterministic repository backed by the canonical Sri Lanka seed dataset."""

    def __init__(self) -> None:
        self._districts = [
            DistrictRecord(
                code=d.code,
                province_code=d.province_code,
                province_name_en=d.province_name_en,
                province_name_si=d.province_name_si,
                province_name_ta=d.province_name_ta,
                name_en=d.name_en,
                name_si=d.name_si,
                name_ta=d.name_ta,
                population=d.population,
                area_km2=d.area_km2,
                urban_share_pct=d.urban_share_pct,
                centroid_lat=d.centroid_lat,
                centroid_lng=d.centroid_lng,
                geometry=d.geometry,
            )
            for d in DISTRICTS_SEED
        ]
        self._moh_areas = [
            MohRecord(
                code=m.code,
                district_code=m.district_code,
                name_en=m.name_en,
                name_si=m.name_si,
                name_ta=m.name_ta,
                is_cmc=m.is_cmc,
                population=m.population,
                centroid_lat=m.centroid_lat,
                centroid_lng=m.centroid_lng,
                geometry=m.geometry,
            )
            for m in MOH_AREAS_SEED
        ]
        self._gn_divisions = [
            GnRecord(
                code=g.code,
                moh_code=g.moh_code,
                district_code=g.district_code,
                name_en=g.name_en,
                name_si=g.name_si,
                name_ta=g.name_ta,
                population=g.population,
                centroid_lat=g.centroid_lat,
                centroid_lng=g.centroid_lng,
                geometry=g.geometry,
            )
            for g in GN_DIVISIONS_SEED
        ]

    async def list_districts(self, *, include_geometry: bool = False) -> list[DistrictRecord]:
        if include_geometry:
            return list(self._districts)
        return [replace(d, geometry=None) for d in self._districts]

    async def get_district(self, code: str) -> DistrictRecord | None:
        normalized = code.upper()
        for district in self._districts:
            if district.code == normalized:
                return district
        return None

    async def list_moh_areas(
        self,
        *,
        district_code: str | None = None,
        include_geometry: bool = False,
    ) -> list[MohRecord]:
        items = self._moh_areas
        if district_code:
            normalized = district_code.upper()
            items = [m for m in items if m.district_code == normalized]
        if include_geometry:
            return list(items)
        return [replace(m, geometry=None) for m in items]

    async def list_gn_divisions(
        self,
        *,
        moh_code: str | None = None,
        district_code: str | None = None,
        include_geometry: bool = False,
    ) -> list[GnRecord]:
        items = self._gn_divisions
        if moh_code:
            normalized_moh = moh_code.upper()
            items = [g for g in items if g.moh_code == normalized_moh]
        if district_code:
            normalized_dist = district_code.upper()
            items = [g for g in items if g.district_code == normalized_dist]
        if include_geometry:
            return list(items)
        return [replace(g, geometry=None) for g in items]

    async def resolve_point(
        self, lat: float, lng: float
    ) -> tuple[DistrictRecord | None, MohRecord | None, GnRecord | None]:
        matched_district = next(
            (
                d
                for d in self._districts
                if d.geometry is not None and point_in_multipolygon(lat, lng, d.geometry)
            ),
            None,
        )
        if matched_district is None:
            return None, None, None

        matched_moh = next(
            (
                m
                for m in self._moh_areas
                if m.district_code == matched_district.code
                and m.geometry is not None
                and point_in_multipolygon(lat, lng, m.geometry)
            ),
            None,
        )
        matched_gn = next(
            (
                g
                for g in self._gn_divisions
                if (matched_moh is None or g.moh_code == matched_moh.code)
                and g.district_code == matched_district.code
                and g.geometry is not None
                and point_in_multipolygon(lat, lng, g.geometry)
            ),
            None,
        )
        return matched_district, matched_moh, matched_gn


class PostgisGeographyRepository:
    """Production repository using PostGIS GIST spatial queries (`ST_Covers`, `ST_AsGeoJSON`)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_districts(self, *, include_geometry: bool = False) -> list[DistrictRecord]:
        stmt = select(
            District.code,
            District.province_code,
            District.province_name_en,
            District.province_name_si,
            District.province_name_ta,
            District.name_en,
            District.name_si,
            District.name_ta,
            District.population,
            District.area_km2,
            District.urban_share_pct,
            func.ST_Y(District.centroid).label("centroid_lat"),
            func.ST_X(District.centroid).label("centroid_lng"),
            func.ST_AsGeoJSON(District.geom).label("geojson")
            if include_geometry
            else literal(None).label("geojson"),
        ).order_by(District.code)
        rows = (await self._session.execute(stmt)).all()
        return [
            DistrictRecord(
                code=r.code,
                province_code=r.province_code,
                province_name_en=r.province_name_en,
                province_name_si=r.province_name_si,
                province_name_ta=r.province_name_ta,
                name_en=r.name_en,
                name_si=r.name_si,
                name_ta=r.name_ta,
                population=r.population,
                area_km2=r.area_km2,
                urban_share_pct=r.urban_share_pct,
                centroid_lat=float(r.centroid_lat),
                centroid_lng=float(r.centroid_lng),
                geometry=json.loads(r.geojson) if include_geometry and r.geojson else None,
            )
            for r in rows
        ]

    async def get_district(self, code: str) -> DistrictRecord | None:
        stmt = select(
            District.code,
            District.province_code,
            District.province_name_en,
            District.province_name_si,
            District.province_name_ta,
            District.name_en,
            District.name_si,
            District.name_ta,
            District.population,
            District.area_km2,
            District.urban_share_pct,
            func.ST_Y(District.centroid).label("centroid_lat"),
            func.ST_X(District.centroid).label("centroid_lng"),
        ).where(District.code == code.upper())
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return DistrictRecord(
            code=row.code,
            province_code=row.province_code,
            province_name_en=row.province_name_en,
            province_name_si=row.province_name_si,
            province_name_ta=row.province_name_ta,
            name_en=row.name_en,
            name_si=row.name_si,
            name_ta=row.name_ta,
            population=row.population,
            area_km2=row.area_km2,
            urban_share_pct=row.urban_share_pct,
            centroid_lat=float(row.centroid_lat),
            centroid_lng=float(row.centroid_lng),
        )

    async def list_moh_areas(
        self,
        *,
        district_code: str | None = None,
        include_geometry: bool = False,
    ) -> list[MohRecord]:
        stmt = select(
            MohArea.code,
            MohArea.district_code,
            MohArea.name_en,
            MohArea.name_si,
            MohArea.name_ta,
            MohArea.is_cmc,
            MohArea.population,
            func.ST_Y(MohArea.centroid).label("centroid_lat"),
            func.ST_X(MohArea.centroid).label("centroid_lng"),
            func.ST_AsGeoJSON(MohArea.geom).label("geojson")
            if include_geometry
            else literal(None).label("geojson"),
        ).order_by(MohArea.code)
        if district_code:
            stmt = stmt.where(MohArea.district_code == district_code.upper())
        rows = (await self._session.execute(stmt)).all()
        return [
            MohRecord(
                code=r.code,
                district_code=r.district_code,
                name_en=r.name_en,
                name_si=r.name_si,
                name_ta=r.name_ta,
                is_cmc=bool(r.is_cmc),
                population=r.population,
                centroid_lat=float(r.centroid_lat),
                centroid_lng=float(r.centroid_lng),
                geometry=json.loads(r.geojson) if include_geometry and r.geojson else None,
            )
            for r in rows
        ]

    async def list_gn_divisions(
        self,
        *,
        moh_code: str | None = None,
        district_code: str | None = None,
        include_geometry: bool = False,
    ) -> list[GnRecord]:
        stmt = select(
            GnDivision.code,
            GnDivision.moh_code,
            GnDivision.district_code,
            GnDivision.name_en,
            GnDivision.name_si,
            GnDivision.name_ta,
            GnDivision.population,
            func.ST_Y(GnDivision.centroid).label("centroid_lat"),
            func.ST_X(GnDivision.centroid).label("centroid_lng"),
            func.ST_AsGeoJSON(GnDivision.geom).label("geojson")
            if include_geometry
            else literal(None).label("geojson"),
        ).order_by(GnDivision.code)
        if moh_code:
            stmt = stmt.where(GnDivision.moh_code == moh_code.upper())
        if district_code:
            stmt = stmt.where(GnDivision.district_code == district_code.upper())
        rows = (await self._session.execute(stmt)).all()
        return [
            GnRecord(
                code=r.code,
                moh_code=r.moh_code,
                district_code=r.district_code,
                name_en=r.name_en,
                name_si=r.name_si,
                name_ta=r.name_ta,
                population=r.population,
                centroid_lat=float(r.centroid_lat),
                centroid_lng=float(r.centroid_lng),
                geometry=json.loads(r.geojson) if include_geometry and r.geojson else None,
            )
            for r in rows
        ]

    async def resolve_point(
        self, lat: float, lng: float
    ) -> tuple[DistrictRecord | None, MohRecord | None, GnRecord | None]:
        point = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)
        district_stmt = (
            select(
                District.code,
                District.province_code,
                District.province_name_en,
                District.province_name_si,
                District.province_name_ta,
                District.name_en,
                District.name_si,
                District.name_ta,
                District.population,
                District.area_km2,
                District.urban_share_pct,
                func.ST_Y(District.centroid).label("centroid_lat"),
                func.ST_X(District.centroid).label("centroid_lng"),
            )
            .where(func.ST_Covers(District.geom, point))
            .limit(1)
        )
        d_row = (await self._session.execute(district_stmt)).one_or_none()
        if d_row is None:
            return None, None, None

        district = DistrictRecord(
            code=d_row.code,
            province_code=d_row.province_code,
            province_name_en=d_row.province_name_en,
            province_name_si=d_row.province_name_si,
            province_name_ta=d_row.province_name_ta,
            name_en=d_row.name_en,
            name_si=d_row.name_si,
            name_ta=d_row.name_ta,
            population=d_row.population,
            area_km2=d_row.area_km2,
            urban_share_pct=d_row.urban_share_pct,
            centroid_lat=float(d_row.centroid_lat),
            centroid_lng=float(d_row.centroid_lng),
        )

        moh_stmt = (
            select(
                MohArea.code,
                MohArea.district_code,
                MohArea.name_en,
                MohArea.name_si,
                MohArea.name_ta,
                MohArea.is_cmc,
                MohArea.population,
                func.ST_Y(MohArea.centroid).label("centroid_lat"),
                func.ST_X(MohArea.centroid).label("centroid_lng"),
            )
            .where(MohArea.district_code == district.code, func.ST_Covers(MohArea.geom, point))
            .limit(1)
        )
        m_row = (await self._session.execute(moh_stmt)).one_or_none()
        moh = (
            MohRecord(
                code=m_row.code,
                district_code=m_row.district_code,
                name_en=m_row.name_en,
                name_si=m_row.name_si,
                name_ta=m_row.name_ta,
                is_cmc=bool(m_row.is_cmc),
                population=m_row.population,
                centroid_lat=float(m_row.centroid_lat),
                centroid_lng=float(m_row.centroid_lng),
            )
            if m_row
            else None
        )

        gn_stmt = (
            select(
                GnDivision.code,
                GnDivision.moh_code,
                GnDivision.district_code,
                GnDivision.name_en,
                GnDivision.name_si,
                GnDivision.name_ta,
                GnDivision.population,
                func.ST_Y(GnDivision.centroid).label("centroid_lat"),
                func.ST_X(GnDivision.centroid).label("centroid_lng"),
            )
            .where(
                GnDivision.district_code == district.code,
                func.ST_Covers(GnDivision.geom, point),
            )
            .limit(1)
        )
        g_row = (await self._session.execute(gn_stmt)).one_or_none()
        gn = (
            GnRecord(
                code=g_row.code,
                moh_code=g_row.moh_code,
                district_code=g_row.district_code,
                name_en=g_row.name_en,
                name_si=g_row.name_si,
                name_ta=g_row.name_ta,
                population=g_row.population,
                centroid_lat=float(g_row.centroid_lat),
                centroid_lng=float(g_row.centroid_lng),
            )
            if g_row
            else None
        )
        return district, moh, gn
