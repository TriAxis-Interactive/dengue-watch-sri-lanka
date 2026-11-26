from __future__ import annotations

import csv
import hashlib
import io
from collections import defaultdict
from datetime import UTC, datetime
from typing import Literal

from fastapi import status

from app.core.config import Settings
from app.core.errors import AppError
from app.core.rbac import AuthenticatedActor
from app.core.security import hash_ip
from app.repositories.atlas import AtlasRepository
from app.repositories.geography import GeographyRepository
from app.repositories.identity import IdentityRepository
from app.schemas.atlas import (
    AtlasCasesResponseDTO,
    AtlasCompareResponseDTO,
    AtlasMetric,
    AtlasYearsResponseDTO,
    AtlasYearSummaryDTO,
    BreedingCategoryCountDTO,
    BreedingSiteProfileBlockDTO,
    ClimateOverlayPointDTO,
    CsvIngestionRequestDTO,
    CsvIngestionResultDTO,
    DistrictComparisonSeriesDTO,
    DistrictContactDTO,
    DistrictDetailAtlasDTO,
    DistrictSnapshotBlockDTO,
    DistrictTrendPointDTO,
    DistrictYearMetricDTO,
    EpidemicMilestoneDTO,
    LocalAdviceBlockDTO,
    MohHotspotDTO,
    SeasonalityPointDTO,
)
from app.schemas.geography import SupportedLocale
from app.services.atlas_seed import SEED_SOURCE_NAME, CaseRow
from app.services.geography import CMC_ROLLUP_NOTES

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

_MONTH_LABELS: dict[SupportedLocale, tuple[str, ...]] = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "si": ("ජන", "පෙබ", "මාර්", "අප්‍රේ", "මැයි", "ජූනි", "ජූලි", "අගෝ", "සැප්", "ඔක්", "නොවැ", "දෙසැ"),
    "ta": ("ஜன", "பெப்", "மார்", "ஏப்", "மே", "ஜூன்", "ஜூலை", "ஆக", "செப்", "அக்", "நவ", "டிச"),
}

_MILESTONES: dict[int, dict[SupportedLocale, tuple[str, Literal["outbreak", "low", "surge"]]]] = {
    2017: {
        "en": ("2017 all-time peak outbreak", "outbreak"),
        "si": ("2017 ඉහළම වසංගත වසර", "outbreak"),
        "ta": ("2017 உச்ச டெங்கு பரவல்", "outbreak"),
    },
    2019: {
        "en": ("2019 major surge (>105,000 cases)", "outbreak"),
        "si": ("2019 විශාල වැඩිවීම (105,000+)", "outbreak"),
        "ta": ("2019 பெரும் அதிகரிப்பு (105,000+)", "outbreak"),
    },
    2020: {
        "en": ("COVID-19 mobility low", "low"),
        "si": ("කොවිඩ්-19 සීමා නිසා අඩුවීම", "low"),
        "ta": ("கோவிட்-19 கட்டுப்பாட்டு குறைவு", "low"),
    },
    2021: {
        "en": ("COVID-19 mobility low", "low"),
        "si": ("කොවිඩ්-19 සීමා නිසා අඩුවීම", "low"),
        "ta": ("கோவிட்-19 கட்டுப்பாட்டு குறைவு", "low"),
    },
    2022: {
        "en": ("Post-pandemic surge", "surge"),
        "si": ("පසු-වසංගත වැඩිවීම", "surge"),
        "ta": ("தொற்றுக்குப் பிந்தைய உயர்வு", "surge"),
    },
    2023: {
        "en": ("Renewed monsoon surge", "surge"),
        "si": ("මෝසම් සමයේ නැවත වැඩිවීම", "surge"),
        "ta": ("பருவமழை கால உயர்வு", "surge"),
    },
    2026: {
        "en": ("2026 outbreak (YTD through Aug)", "outbreak"),
        "si": ("2026 වසංගතය (අගෝස්තු දක්වා)", "outbreak"),
        "ta": ("2026 பரவல் (ஆகஸ்ட் வரை)", "outbreak"),
    },
}

_LOCAL_ADVICE_COPY: dict[SupportedLocale, tuple[str, list[str], list[str]]] = {
    "en": (
        "Monsoon & Inter-Monsoon High Transmission Watch",
        [
            "Run a weekly 10-minute check of roof gutters, plant saucers, fridge trays, and tyres.",
            "Scrub the inside walls of water containers — Aedes eggs survive dry for months.",
            (
                "Inspect school yards, construction sumps, and workplace drains "
                "after every heavy rain."
            ),
        ],
        [
            "Weekly community clean-up day (co-ordinated with local MOH / PHI office)",
            "School & workplace mosquito-free premises checklist drive",
        ],
    ),
    "si": (
        "මෝසම් සහ අන්තර්-මෝසම් අවදානම් කාලය",
        [
            (
                "සතිපතා මිනිත්තු 10 ක් වැහි පීලි, මල් පෝච්චි තැටි, ශීතකරණ තැටි "
                "සහ ටයර් පරීක්ෂා කරන්න."
            ),
            (
                "ජල භාජනවල ඇතුළු බිත්ති හොඳින් අතුල්ලා සෝදන්න — ඩෙංගු බිත්තර "
                "මාස ගණනක් වියළිව පවතී."
            ),
            "තද වැසිවලින් පසු පාසල්, ඉදිකිරීම් ස්ථාන සහ කාර්යාල කාණු පිරිසිදු කරන්න.",
        ],
        [
            "ප්‍රාදේශීය MOH / PHI කාර්යාලය සමඟ සතිපතා ප්‍රජා පිරිසිදු කිරීමේ වැඩසටහන",
            "පාසල් සහ සේවා ස්ථාන මදුරු-රහිත පරිශ්‍ර පරීක්ෂා කිරීම",
        ],
    ),
    "ta": (
        "பருவமழை மற்றும் இடைப் பருவமழை எச்சரிக்கை காலம்",
        [
            (
                "வாரந்தோறும் 10 நிமிடங்கள் கூரை வடிகால், பூச்சட்டி தட்டு, "
                "குளிர்சாதனப் பெட்டி தட்டு மற்றும் டயர்களை சரிபார்க்கவும்."
            ),
            (
                "நீர் பாத்திரங்களின் உள்பக்கச் சுவர்களை நன்றாகத் தேய்த்துக் கழுவவும் — "
                "ஏடிஸ் முட்டைகள் பல மாதங்கள் உயிர்வாழும்."
            ),
            "கனமழைக்குப் பிறகு பாடசாலைகள், கட்டுமான தளங்கள் மற்றும் வடிகால்களை சுத்தம் செய்யவும்.",
        ],
        [
            "உள்ளூர் MOH / PHI அலுவலகத்துடன் வாராந்திர சமூக சுத்தப்படுத்தல்",
            "பாடசாலை மற்றும் பணியிட நுளம்பற்ற வளாக பரிசோதனை இயக்கம்",
        ],
    ),
}

_BREEDING_PROFILE_NOTES: dict[SupportedLocale, str] = {
    "en": (
        "Live district breeding-site breakdown populates automatically "
        "from verified Phase 5 citizen reports."
    ),
    "si": (
        "තහවුරු කළ පුරවැසි වාර්තා (අදියර 5) එක්වන විට දිස්ත්‍රික් මදුරු "
        "බෝවන ස්ථාන දත්ත මෙහි ස්වයංක්‍රීයව යාවත්කාලීන වේ."
    ),
    "ta": (
        "உறுதிப்படுத்தப்பட்ட குடிமக்கள் புகார்கள் (கட்டம் 5) சேரும்போது "
        "மாவட்ட நுளம்பு பெருகும் இடங்களின் விவரம் தானாகப் புதுப்பிக்கப்படும்."
    ),
}


def sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR) on CSV export."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _CSV_FORMULA_PREFIXES:
        return f"'{text}"
    return text


def _localized(en: str, si: str, ta: str, locale: SupportedLocale) -> str:
    if locale == "si":
        return si
    if locale == "ta":
        return ta
    return en


def _compute_rate(cases: int | None, population: int) -> float | None:
    if cases is None or population <= 0:
        return None
    return round((cases / population) * 100_000.0, 1)


def _aggregate_year(rows: list[CaseRow]) -> tuple[int | None, int | None, int]:
    """Sum non-null monthly rows. Returns (None, None, missing_count) if NO month has data."""
    valid_cases = [r.cases for r in rows if r.cases is not None]
    valid_deaths = [r.deaths for r in rows if r.deaths is not None]
    missing = 12 - len(valid_cases)
    if not valid_cases:
        return None, None, 12
    total_cases = sum(valid_cases)
    total_deaths = sum(valid_deaths) if valid_deaths else None
    return total_cases, total_deaths, max(0, missing)


class AtlasService:
    def __init__(
        self,
        *,
        atlas_repo: AtlasRepository,
        geo_repo: GeographyRepository,
        identity_repo: IdentityRepository,
        settings: Settings,
    ) -> None:
        self._atlas = atlas_repo
        self._geo = geo_repo
        self._identity = identity_repo
        self._settings = settings

    async def get_years_overview(
        self, *, locale: SupportedLocale = "en"
    ) -> AtlasYearsResponseDTO:
        all_rows = await self._atlas.list_case_rows(area_level="district")
        by_year_district: dict[int, dict[str, list[CaseRow]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for row in all_rows:
            by_year_district[row.year][row.area_code].append(row)

        years_list: list[AtlasYearSummaryDTO] = []
        for year in sorted(by_year_district):
            nat_cases = 0
            nat_deaths = 0
            with_data = 0
            for district_rows in by_year_district[year].values():
                c, d, _missing = _aggregate_year(district_rows)
                if c is not None:
                    with_data += 1
                    nat_cases += c
                if d is not None:
                    nat_deaths += d

            milestone_dto: EpidemicMilestoneDTO | None = None
            if year in _MILESTONES:
                label, kind = _MILESTONES[year][locale]
                milestone_dto = EpidemicMilestoneDTO(year=year, label=label, kind=kind)

            years_list.append(
                AtlasYearSummaryDTO(
                    year=year,
                    national_cases=nat_cases,
                    national_deaths=nat_deaths,
                    districts_with_data=with_data,
                    is_partial_year=(year == 2026),
                    milestone=milestone_dto,
                )
            )

        min_y = years_list[0].year if years_list else 2010
        max_y = years_list[-1].year if years_list else 2026
        return AtlasYearsResponseDTO(
            min_year=min_y,
            max_year=max_y,
            years=years_list,
            source_note=SEED_SOURCE_NAME,
        )

    async def get_cases_by_year(
        self,
        *,
        year: int,
        metric: AtlasMetric = "cases",
        locale: SupportedLocale = "en",
    ) -> AtlasCasesResponseDTO:
        districts = await self._geo.list_districts(include_geometry=False)
        rows = await self._atlas.list_case_rows(area_level="district", year=year)
        rows_by_code: dict[str, list[CaseRow]] = defaultdict(list)
        for row in rows:
            rows_by_code[row.area_code].append(row)

        raw_items: list[DistrictYearMetricDTO] = []
        nat_cases = 0
        nat_deaths = 0

        for d in districts:
            cases_total, deaths_total, missing_months = _aggregate_year(
                rows_by_code.get(d.code, [])
            )
            rate = _compute_rate(cases_total, d.population)
            if cases_total is not None:
                nat_cases += cases_total
            if deaths_total is not None:
                nat_deaths += deaths_total
            raw_items.append(
                DistrictYearMetricDTO(
                    district_code=d.code,
                    name=_localized(d.name_en, d.name_si, d.name_ta, locale),
                    province_name=_localized(
                        d.province_name_en, d.province_name_si, d.province_name_ta, locale
                    ),
                    population=d.population,
                    cases=cases_total,
                    deaths=deaths_total,
                    rate_per_100k=rate,
                    rank=None,
                    has_data=cases_total is not None,
                    missing_months=missing_months,
                    cmc_included=(d.code == "LK-11"),
                )
            )

        # Assign deterministic rank based on selected metric (NULLs stay unranked)
        def _sort_val(item: DistrictYearMetricDTO) -> float:
            if metric == "rate_per_100k":
                return item.rate_per_100k if item.rate_per_100k is not None else -1.0
            if metric == "deaths":
                return float(item.deaths) if item.deaths is not None else -1.0
            return float(item.cases) if item.cases is not None else -1.0

        ranked_order = sorted(
            [i for i in raw_items if i.has_data],
            key=lambda x: (-_sort_val(x), x.district_code),
        )
        rank_map = {item.district_code: idx + 1 for idx, item in enumerate(ranked_order)}
        final_items = [
            item.model_copy(update={"rank": rank_map.get(item.district_code)})
            for item in raw_items
        ]
        final_items.sort(key=lambda x: (x.rank is None, x.rank or 999, x.district_code))

        return AtlasCasesResponseDTO(
            year=year,
            metric=metric,
            national_cases=nat_cases,
            national_deaths=nat_deaths,
            districts=final_items,
            source_note=SEED_SOURCE_NAME,
        )

    async def get_district_detail(
        self,
        *,
        district_code: str,
        from_year: int = 2010,
        locale: SupportedLocale = "en",
    ) -> DistrictDetailAtlasDTO:
        normalized = district_code.upper()
        district = await self._geo.get_district(normalized)
        if district is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                title="District Not Found",
                detail=f"District code '{district_code}' does not exist.",
                error_type="https://denguewatch.lk/errors/district-not-found",
            )

        district_rows = await self._atlas.list_case_rows(
            area_level="district", area_code=normalized, from_year=from_year
        )
        by_year: dict[int, list[CaseRow]] = defaultdict(list)
        by_month: dict[int, list[int]] = defaultdict(list)
        for r in district_rows:
            by_year[r.year].append(r)
            if r.cases is not None:
                by_month[r.month].append(r.cases)

        latest_year = max(by_year) if by_year else 2026
        latest_ranking = await self.get_cases_by_year(
            year=latest_year, metric="cases", locale=locale
        )
        latest_entry = next(
            (i for i in latest_ranking.districts if i.district_code == normalized), None
        )

        # Block 1: Snapshot
        moh_records = await self._geo.list_moh_areas(
            district_code=normalized, include_geometry=False
        )
        has_cmc = any(m.is_cmc for m in moh_records)
        snapshot = DistrictSnapshotBlockDTO(
            district_code=district.code,
            name=_localized(district.name_en, district.name_si, district.name_ta, locale),
            province_name=_localized(
                district.province_name_en,
                district.province_name_si,
                district.province_name_ta,
                locale,
            ),
            population=district.population,
            area_km2=district.area_km2,
            urban_share_pct=district.urban_share_pct,
            latest_year=latest_year,
            cases_ytd=latest_entry.cases if latest_entry else None,
            deaths_ytd=latest_entry.deaths if latest_entry else None,
            rate_per_100k=latest_entry.rate_per_100k if latest_entry else None,
            national_rank=latest_entry.rank if latest_entry else None,
            cmc_rollup_note=CMC_ROLLUP_NOTES[locale] if has_cmc else None,
        )

        # Block 2: Yearly Trend (2010 to latest)
        trend: list[DistrictTrendPointDTO] = []
        for year in sorted(by_year):
            c, d, missing = _aggregate_year(by_year[year])
            milestone_label = _MILESTONES[year][locale][0] if year in _MILESTONES else None
            trend.append(
                DistrictTrendPointDTO(
                    year=year,
                    cases=c,
                    deaths=d,
                    rate_per_100k=_compute_rate(c, district.population),
                    has_data=c is not None,
                    missing_months=missing,
                    milestone_label=milestone_label,
                )
            )

        # Block 3: Seasonality (12-month average)
        month_labels = _MONTH_LABELS[locale]
        seasonality: list[SeasonalityPointDTO] = []
        avg_by_month: dict[int, float | None] = {}
        for m in range(1, 13):
            vals = by_month.get(m, [])
            avg_val = round(sum(vals) / len(vals), 1) if vals else None
            avg_by_month[m] = avg_val
            seasonality.append(
                SeasonalityPointDTO(month=m, month_label=month_labels[m - 1], avg_cases=avg_val)
            )

        # Block 4: MOH Hotspots (explicitly includes CMC for Colombo)
        moh_hotspots: list[MohHotspotDTO] = []
        for moh in moh_records:
            moh_rows = await self._atlas.list_case_rows(
                area_level="moh", area_code=moh.code, year=latest_year
            )
            m_cases, _m_deaths, _m_missing = _aggregate_year(moh_rows)
            moh_hotspots.append(
                MohHotspotDTO(
                    moh_code=moh.code,
                    name=_localized(moh.name_en, moh.name_si, moh.name_ta, locale),
                    is_cmc=moh.is_cmc,
                    year=latest_year,
                    cases=m_cases,
                    rate_per_100k=_compute_rate(m_cases, moh.population),
                )
            )
        moh_hotspots.sort(key=lambda h: (h.cases is None, -(h.cases or 0), h.moh_code))

        # Block 5: Climate Overlay
        climate_rows = await self._atlas.list_climate_rows(normalized)
        climate_by_month = {c.month: c for c in climate_rows}
        climate_overlay = [
            ClimateOverlayPointDTO(
                month=m,
                month_label=month_labels[m - 1],
                avg_cases=avg_by_month[m],
                rainfall_mm=climate_by_month[m].rainfall_mm if m in climate_by_month else None,
                temp_c=climate_by_month[m].temp_c if m in climate_by_month else None,
                humidity_pct=climate_by_month[m].humidity_pct if m in climate_by_month else None,
            )
            for m in range(1, 13)
        ]

        # Block 6: Breeding-Site Profile (ready for Phase 5 verified citizen reports)
        breeding_profile = BreedingSiteProfileBlockDTO(
            total_verified_reports=0,
            status_note=_BREEDING_PROFILE_NOTES[locale],
            top_categories=[
                BreedingCategoryCountDTO(
                    category="discarded_containers",
                    label=_localized(
                        "Discarded containers & tyres",
                        "ඉවතලන භාජන සහ ටයර්",
                        "நிராகரிக்கப்பட்ட கொள்கலன்கள் மற்றும் டயர்கள்",
                        locale,
                    ),
                    verified_reports=0,
                ),
                BreedingCategoryCountDTO(
                    category="roof_gutters",
                    label=_localized(
                        "Blocked roof gutters & drains",
                        "අවහිර වූ වැහි පීලි සහ කාණු",
                        "அடைபட்ட கூரை வடிகால்கள்",
                        locale,
                    ),
                    verified_reports=0,
                ),
                BreedingCategoryCountDTO(
                    category="water_storage",
                    label=_localized(
                        "Open water storage barrels & vases",
                        "විවෘත ජල ටැංකි සහ මල් බඳුන්",
                        "திறந்த நீர் சேமிப்பு பீப்பாய்கள்",
                        locale,
                    ),
                    verified_reports=0,
                ),
            ],
        )

        # Block 7: Contacts
        raw_contacts = await self._atlas.list_contacts(normalized)
        contacts = [
            DistrictContactDTO(
                contact_type=c.contact_type,
                name=_localized(c.name_en, c.name_si, c.name_ta, locale),
                phone=c.phone,
                address=_localized(c.address_en, c.address_si, c.address_ta, locale),
                lat=c.lat,
                lng=c.lng,
            )
            for c in raw_contacts
        ]

        # Block 8: Local Advice
        season_label, actions, campaigns = _LOCAL_ADVICE_COPY[locale]
        local_advice = LocalAdviceBlockDTO(
            season_label=season_label,
            actions=actions,
            active_campaigns=campaigns,
        )

        return DistrictDetailAtlasDTO(
            snapshot=snapshot,
            trend=trend,
            seasonality=seasonality,
            moh_hotspots=moh_hotspots,
            climate_overlay=climate_overlay,
            breeding_site_profile=breeding_profile,
            contacts=contacts,
            local_advice=local_advice,
            source_note=SEED_SOURCE_NAME,
        )

    async def compare_districts(
        self,
        *,
        codes: list[str],
        from_year: int = 2010,
        locale: SupportedLocale = "en",
    ) -> AtlasCompareResponseDTO:
        unique_codes = list(dict.fromkeys(c.strip().upper() for c in codes if c.strip()))
        if not (2 <= len(unique_codes) <= 3):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                title="Invalid District Comparison Selection",
                detail="Please select between 2 and 3 distinct districts to compare.",
                error_type="https://denguewatch.lk/errors/invalid-compare-selection",
            )

        series: list[DistrictComparisonSeriesDTO] = []
        latest_year = 2026
        for code in unique_codes:
            detail = await self.get_district_detail(
                district_code=code, from_year=from_year, locale=locale
            )
            latest_year = detail.snapshot.latest_year
            series.append(
                DistrictComparisonSeriesDTO(
                    district_code=detail.snapshot.district_code,
                    name=detail.snapshot.name,
                    population=detail.snapshot.population,
                    latest_cases=detail.snapshot.cases_ytd,
                    latest_rate_per_100k=detail.snapshot.rate_per_100k,
                    trend=detail.trend,
                    seasonality=detail.seasonality,
                )
            )
        return AtlasCompareResponseDTO(
            from_year=from_year,
            latest_year=latest_year,
            districts=series,
        )

    async def export_cases_csv(
        self,
        *,
        year: int | None = None,
        codes: list[str] | None = None,
        locale: SupportedLocale = "en",
    ) -> str:
        districts = {d.code: d for d in await self._geo.list_districts(include_geometry=False)}
        rows = await self._atlas.list_case_rows(area_level="district", year=year)
        code_filter = {c.strip().upper() for c in codes if c.strip()} if codes else None

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "district_code",
                "district_name",
                "year",
                "month",
                "cases",
                "deaths",
                "population",
                "source_name",
            ]
        )
        for row in rows:
            if code_filter and row.area_code not in code_filter:
                continue
            d = districts.get(row.area_code)
            d_name = (
                _localized(d.name_en, d.name_si, d.name_ta, locale) if d else row.area_code
            )
            pop = d.population if d else ""
            writer.writerow(
                [
                    sanitize_csv_cell(row.area_code),
                    sanitize_csv_cell(d_name),
                    sanitize_csv_cell(row.year),
                    sanitize_csv_cell(row.month),
                    "" if row.cases is None else sanitize_csv_cell(row.cases),
                    "" if row.deaths is None else sanitize_csv_cell(row.deaths),
                    sanitize_csv_cell(pop),
                    sanitize_csv_cell(row.source_name),
                ]
            )
        return output.getvalue()

    async def ingest_cases_csv(
        self,
        *,
        payload: CsvIngestionRequestDTO,
        actor: AuthenticatedActor,
        client_ip: str | None,
        request_id: str | None,
    ) -> CsvIngestionResultDTO:
        raw_bytes = payload.csv_content.encode("utf-8")
        file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        raw_file_key = f"audit/dengue_cases/{file_sha256[:16]}.csv"

        valid_districts = {d.code for d in await self._geo.list_districts(include_geometry=False)}
        valid_mohs = {m.code for m in await self._geo.list_moh_areas(include_geometry=False)}

        reader = csv.DictReader(io.StringIO(payload.csv_content))
        required_cols = {"area_level", "area_code", "year", "month", "cases"}
        if reader.fieldnames is None or not required_cols.issubset(set(reader.fieldnames)):
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                title="Invalid CSV Schema",
                detail=(
                    "CSV must include required headers: "
                    "area_level, area_code, year, month, cases (optional: deaths)."
                ),
                error_type="https://denguewatch.lk/errors/invalid-csv-schema",
            )

        parsed_rows: list[CaseRow] = []
        null_value_rows = 0
        now = datetime.now(UTC)

        for idx, raw_row in enumerate(reader, start=2):
            area_level = (raw_row.get("area_level") or "").strip().lower()
            area_code = (raw_row.get("area_code") or "").strip().upper()
            if area_level not in {"district", "moh"}:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Invalid Row",
                    detail=f"Row {idx}: area_level must be 'district' or 'moh'.",
                    error_type="https://denguewatch.lk/errors/invalid-csv-row",
                )
            if area_level == "district" and area_code not in valid_districts:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Unknown District Code",
                    detail=f"Row {idx}: unknown district code '{area_code}'.",
                    error_type="https://denguewatch.lk/errors/invalid-csv-row",
                )
            if area_level == "moh" and area_code not in valid_mohs:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Unknown MOH Code",
                    detail=f"Row {idx}: unknown MOH code '{area_code}'.",
                    error_type="https://denguewatch.lk/errors/invalid-csv-row",
                )

            try:
                year_val = int((raw_row.get("year") or "").strip())
                month_val = int((raw_row.get("month") or "").strip())
            except ValueError as exc:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Invalid Period",
                    detail=f"Row {idx}: year and month must be integers.",
                    error_type="https://denguewatch.lk/errors/invalid-csv-row",
                ) from exc

            if not (2010 <= year_val <= 2100) or not (1 <= month_val <= 12):
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Out-of-Range Period",
                    detail=f"Row {idx}: year must be >=2010 and month must be 1..12.",
                    error_type="https://denguewatch.lk/errors/invalid-csv-row",
                )

            cases_val = self._parse_nullable_int(raw_row.get("cases"), row_num=idx, col="cases")
            deaths_val = self._parse_nullable_int(raw_row.get("deaths"), row_num=idx, col="deaths")
            if cases_val is None:
                null_value_rows += 1

            parsed_rows.append(
                CaseRow(
                    area_level=area_level,
                    area_code=area_code,
                    year=year_val,
                    month=month_val,
                    cases=cases_val,
                    deaths=deaths_val,
                    source_name=payload.source_name.strip(),
                    raw_file_key=raw_file_key,
                    loaded_on=now,
                )
            )

        inserted, updated = await self._atlas.upsert_case_rows(
            parsed_rows, dry_run=payload.dry_run
        )
        run = await self._atlas.record_ingestion_run(
            dataset_type="dengue_cases",
            source_name=payload.source_name.strip(),
            file_sha256=file_sha256,
            raw_file_key=raw_file_key,
            rows_processed=len(parsed_rows),
            rows_inserted=inserted,
            rows_updated=updated,
            rows_skipped=0,
            is_dry_run=payload.dry_run,
            actor_id=actor.user_id,
        )
        await self._identity.append_audit_log(
            actor_id=actor.user_id,
            actor_role=actor.role.value,
            action="atlas.cases.ingested",
            resource_type="data_ingestion_run",
            resource_id=run.id,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={
                "source_name": run.source_name,
                "file_sha256": file_sha256,
                "is_dry_run": payload.dry_run,
                "rows_processed": run.rows_processed,
                "null_value_rows": null_value_rows,
            },
        )
        return CsvIngestionResultDTO(
            run_id=run.id,
            source_name=run.source_name,
            file_sha256=run.file_sha256,
            raw_file_key=run.raw_file_key,
            is_dry_run=run.is_dry_run,
            rows_processed=run.rows_processed,
            rows_inserted=run.rows_inserted,
            rows_updated=run.rows_updated,
            rows_skipped=run.rows_skipped,
            null_value_rows=null_value_rows,
            created_at=run.created_at,
        )

    @staticmethod
    def _parse_nullable_int(raw: str | None, *, row_num: int, col: str) -> int | None:
        if raw is None:
            return None
        stripped = raw.strip()
        if not stripped or stripped.upper() in {"NULL", "NA", "N/A", "NONE"}:
            return None
        try:
            value = int(stripped)
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                title="Invalid Numeric Value",
                detail=f"Row {row_num}: '{col}' must be a non-negative integer or blank for NULL.",
                error_type="https://denguewatch.lk/errors/invalid-csv-row",
            ) from exc
        if value < 0:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                title="Negative Value Forbidden",
                detail=f"Row {row_num}: '{col}' cannot be negative.",
                error_type="https://denguewatch.lk/errors/invalid-csv-row",
            )
        return value
