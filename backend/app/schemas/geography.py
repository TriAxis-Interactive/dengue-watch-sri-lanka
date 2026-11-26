from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SupportedLocale = Literal["si", "ta", "en"]
AdminLevel = Literal["district", "moh", "gn"]


class CoordinateDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)


class DistrictSummaryDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    province_code: str
    province_name: str
    name: str
    name_en: str
    name_si: str
    name_ta: str
    population: int
    area_km2: float
    urban_share_pct: float
    centroid: CoordinateDTO


class MohAreaSummaryDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    district_code: str
    name: str
    name_en: str
    name_si: str
    name_ta: str
    is_cmc: bool
    population: int
    centroid: CoordinateDTO


class GnDivisionSummaryDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    moh_code: str
    district_code: str
    name: str
    name_en: str
    name_si: str
    name_ta: str
    population: int
    centroid: CoordinateDTO


class DistrictDetailDTO(DistrictSummaryDTO):
    moh_areas: list[MohAreaSummaryDTO]
    cmc_rollup_note: str | None = None


class SpatialResolutionDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    within_sri_lanka: bool
    coordinate: CoordinateDTO
    district: DistrictSummaryDTO | None = None
    moh_area: MohAreaSummaryDTO | None = None
    gn_division: GnDivisionSummaryDTO | None = None


class GeoJsonFeatureDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["Feature"] = "Feature"
    id: str
    properties: dict[str, Any]
    geometry: dict[str, Any]


class GeoJsonFeatureCollectionDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["FeatureCollection"] = "FeatureCollection"
    level: AdminLevel
    feature_count: int
    features: list[GeoJsonFeatureDTO]
