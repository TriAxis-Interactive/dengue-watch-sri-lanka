from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AtlasMetric = Literal["cases", "rate_per_100k", "deaths"]


class EpidemicMilestoneDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int
    label: str
    kind: Literal["outbreak", "low", "surge"]


class AtlasYearSummaryDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int
    national_cases: int
    national_deaths: int
    districts_with_data: int
    is_partial_year: bool = False
    milestone: EpidemicMilestoneDTO | None = None


class AtlasYearsResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_year: int
    max_year: int
    years: list[AtlasYearSummaryDTO]
    source_note: str


class DistrictYearMetricDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    district_code: str
    name: str
    province_name: str
    population: int
    cases: int | None
    deaths: int | None
    rate_per_100k: float | None
    rank: int | None
    has_data: bool
    missing_months: int
    cmc_included: bool = False


class AtlasCasesResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int
    metric: AtlasMetric
    national_cases: int
    national_deaths: int
    districts: list[DistrictYearMetricDTO]
    source_note: str


class DistrictSnapshotBlockDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    district_code: str
    name: str
    province_name: str
    population: int
    area_km2: float
    urban_share_pct: float
    latest_year: int
    cases_ytd: int | None
    deaths_ytd: int | None
    rate_per_100k: float | None
    national_rank: int | None
    cmc_rollup_note: str | None = None


class DistrictTrendPointDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int
    cases: int | None
    deaths: int | None
    rate_per_100k: float | None
    has_data: bool
    missing_months: int
    milestone_label: str | None = None


class SeasonalityPointDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    month: int
    month_label: str
    avg_cases: float | None


class MohHotspotDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    moh_code: str
    name: str
    is_cmc: bool
    year: int
    cases: int | None
    rate_per_100k: float | None


class ClimateOverlayPointDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    month: int
    month_label: str
    avg_cases: float | None
    rainfall_mm: float | None
    temp_c: float | None
    humidity_pct: float | None


class BreedingCategoryCountDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    label: str
    verified_reports: int


class BreedingSiteProfileBlockDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_verified_reports: int
    status_note: str
    top_categories: list[BreedingCategoryCountDTO]


class DistrictContactDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact_type: Literal["rdhs_office", "phi_hotline", "hospital", "moh_clinic"]
    name: str
    phone: str
    address: str
    lat: float | None = None
    lng: float | None = None


class LocalAdviceBlockDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    season_label: str
    actions: list[str]
    active_campaigns: list[str]


class DistrictDetailAtlasDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot: DistrictSnapshotBlockDTO
    trend: list[DistrictTrendPointDTO]
    seasonality: list[SeasonalityPointDTO]
    moh_hotspots: list[MohHotspotDTO]
    climate_overlay: list[ClimateOverlayPointDTO]
    breeding_site_profile: BreedingSiteProfileBlockDTO
    contacts: list[DistrictContactDTO]
    local_advice: LocalAdviceBlockDTO
    source_note: str


class DistrictComparisonSeriesDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    district_code: str
    name: str
    population: int
    latest_cases: int | None
    latest_rate_per_100k: float | None
    trend: list[DistrictTrendPointDTO]
    seasonality: list[SeasonalityPointDTO]


class AtlasCompareResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_year: int
    latest_year: int
    districts: list[DistrictComparisonSeriesDTO]


class CsvIngestionRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_name: str = Field(..., min_length=3, max_length=160)
    csv_content: str = Field(..., min_length=10, max_length=5_000_000)
    dry_run: bool = False


class CsvIngestionResultDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    source_name: str
    file_sha256: str
    raw_file_key: str
    is_dry_run: bool
    rows_processed: int
    rows_inserted: int
    rows_updated: int
    rows_skipped: int
    null_value_rows: int
    created_at: datetime
