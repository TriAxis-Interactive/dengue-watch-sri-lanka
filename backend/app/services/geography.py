from __future__ import annotations

from fastapi import status

from app.core.errors import AppError
from app.repositories.geography import (
    DistrictRecord,
    GeographyRepository,
    GnRecord,
    MohRecord,
)
from app.schemas.geography import (
    AdminLevel,
    CoordinateDTO,
    DistrictDetailDTO,
    DistrictSummaryDTO,
    GeoJsonFeatureCollectionDTO,
    GeoJsonFeatureDTO,
    GnDivisionSummaryDTO,
    MohAreaSummaryDTO,
    SpatialResolutionDTO,
    SupportedLocale,
)
from app.services.spatial_math import compute_etag, is_in_sri_lanka_bbox

CMC_ROLLUP_NOTES: dict[SupportedLocale, str] = {
    "en": (
        "Colombo District totals include Colombo Municipal Council (CMC) for canonical "
        "25-district comparison; CMC is shown separately in the MOH breakdown."
    ),
    "si": (
        "කොළඹ දිස්ත්‍රික් එකතුවට කොළඹ මහ නගර සභාව (CMC) ඇතුළත් වේ; "
        "CMC දත්ත MOH බෙදීම තුළ වෙනම දැක්වේ."
    ),
    "ta": (
        "கொழும்பு மாவட்ட மொத்தத்தில் கொழும்பு மாநகர சபை (CMC) உள்ளடக்கப்பட்டுள்ளது; "
        "CMC தரவுகள் MOH பிரிவில் தனியாகக் காட்டப்படுகின்றன."
    ),
}


def _localized(en: str, si: str, ta: str, locale: SupportedLocale) -> str:
    if locale == "si":
        return si
    if locale == "ta":
        return ta
    return en


def _to_district_dto(record: DistrictRecord, locale: SupportedLocale) -> DistrictSummaryDTO:
    return DistrictSummaryDTO(
        code=record.code,
        province_code=record.province_code,
        province_name=_localized(
            record.province_name_en, record.province_name_si, record.province_name_ta, locale
        ),
        name=_localized(record.name_en, record.name_si, record.name_ta, locale),
        name_en=record.name_en,
        name_si=record.name_si,
        name_ta=record.name_ta,
        population=record.population,
        area_km2=record.area_km2,
        urban_share_pct=record.urban_share_pct,
        centroid=CoordinateDTO(lat=record.centroid_lat, lng=record.centroid_lng),
    )


def _to_moh_dto(record: MohRecord, locale: SupportedLocale) -> MohAreaSummaryDTO:
    return MohAreaSummaryDTO(
        code=record.code,
        district_code=record.district_code,
        name=_localized(record.name_en, record.name_si, record.name_ta, locale),
        name_en=record.name_en,
        name_si=record.name_si,
        name_ta=record.name_ta,
        is_cmc=record.is_cmc,
        population=record.population,
        centroid=CoordinateDTO(lat=record.centroid_lat, lng=record.centroid_lng),
    )


def _to_gn_dto(record: GnRecord, locale: SupportedLocale) -> GnDivisionSummaryDTO:
    return GnDivisionSummaryDTO(
        code=record.code,
        moh_code=record.moh_code,
        district_code=record.district_code,
        name=_localized(record.name_en, record.name_si, record.name_ta, locale),
        name_en=record.name_en,
        name_si=record.name_si,
        name_ta=record.name_ta,
        population=record.population,
        centroid=CoordinateDTO(lat=record.centroid_lat, lng=record.centroid_lng),
    )


class GeographyService:
    def __init__(self, repository: GeographyRepository) -> None:
        self._repo = repository

    async def list_districts(self, locale: SupportedLocale = "en") -> list[DistrictSummaryDTO]:
        records = await self._repo.list_districts(include_geometry=False)
        return [_to_district_dto(item, locale) for item in records]

    async def get_district_detail(
        self, code: str, locale: SupportedLocale = "en"
    ) -> DistrictDetailDTO:
        district = await self._repo.get_district(code)
        if district is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                title="District Not Found",
                detail=(
                    f"District code '{code}' does not exist in Sri Lanka's "
                    "25-district registry."
                ),
                error_type="https://denguewatch.lk/errors/district-not-found",
            )
        moh_records = await self._repo.list_moh_areas(
            district_code=district.code, include_geometry=False
        )
        base = _to_district_dto(district, locale)
        has_cmc = any(m.is_cmc for m in moh_records)
        return DistrictDetailDTO(
            **base.model_dump(),
            moh_areas=[_to_moh_dto(m, locale) for m in moh_records],
            cmc_rollup_note=CMC_ROLLUP_NOTES[locale] if has_cmc else None,
        )

    async def get_boundaries_geojson(
        self,
        *,
        level: AdminLevel,
        locale: SupportedLocale = "en",
        parent_code: str | None = None,
    ) -> tuple[GeoJsonFeatureCollectionDTO, str]:
        features: list[GeoJsonFeatureDTO] = []

        if level == "district":
            districts = await self._repo.list_districts(include_geometry=True)
            for d in districts:
                if d.geometry is None:
                    continue
                features.append(
                    GeoJsonFeatureDTO(
                        id=d.code,
                        properties={
                            "code": d.code,
                            "province_code": d.province_code,
                            "name": _localized(d.name_en, d.name_si, d.name_ta, locale),
                            "name_en": d.name_en,
                            "name_si": d.name_si,
                            "name_ta": d.name_ta,
                            "population": d.population,
                            "area_km2": d.area_km2,
                            "urban_share_pct": d.urban_share_pct,
                        },
                        geometry=d.geometry,
                    )
                )
        elif level == "moh":
            moh_areas = await self._repo.list_moh_areas(
                district_code=parent_code, include_geometry=True
            )
            for m in moh_areas:
                if m.geometry is None:
                    continue
                features.append(
                    GeoJsonFeatureDTO(
                        id=m.code,
                        properties={
                            "code": m.code,
                            "district_code": m.district_code,
                            "name": _localized(m.name_en, m.name_si, m.name_ta, locale),
                            "is_cmc": m.is_cmc,
                            "population": m.population,
                        },
                        geometry=m.geometry,
                    )
                )
        else:
            moh_filter = (
                parent_code if parent_code and parent_code.upper().startswith("MOH-") else None
            )
            district_filter = (
                parent_code if parent_code and parent_code.upper().startswith("LK-") else None
            )
            gn_divisions = await self._repo.list_gn_divisions(
                moh_code=moh_filter,
                district_code=district_filter,
                include_geometry=True,
            )
            for g in gn_divisions:
                if g.geometry is None:
                    continue
                features.append(
                    GeoJsonFeatureDTO(
                        id=g.code,
                        properties={
                            "code": g.code,
                            "moh_code": g.moh_code,
                            "district_code": g.district_code,
                            "name": _localized(g.name_en, g.name_si, g.name_ta, locale),
                            "population": g.population,
                        },
                        geometry=g.geometry,
                    )
                )

        collection = GeoJsonFeatureCollectionDTO(
            level=level,
            feature_count=len(features),
            features=features,
        )
        etag = compute_etag(collection.model_dump())
        return collection, etag

    async def resolve_coordinate(
        self, *, lat: float, lng: float, locale: SupportedLocale = "en"
    ) -> SpatialResolutionDTO:
        coord = CoordinateDTO(lat=lat, lng=lng)
        if not is_in_sri_lanka_bbox(lat, lng):
            return SpatialResolutionDTO(within_sri_lanka=False, coordinate=coord)

        district, moh, gn = await self._repo.resolve_point(lat, lng)
        if district is None:
            return SpatialResolutionDTO(within_sri_lanka=False, coordinate=coord)

        return SpatialResolutionDTO(
            within_sri_lanka=True,
            coordinate=coord,
            district=_to_district_dto(district, locale),
            moh_area=_to_moh_dto(moh, locale) if moh else None,
            gn_division=_to_gn_dto(gn, locale) if gn else None,
        )
