from __future__ import annotations

import asyncio

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.database import close_database, get_session_factory
from app.models.geography import District, GnDivision, MohArea
from app.services.geography_seed import DISTRICTS_SEED, GN_DIVISIONS_SEED, MOH_AREAS_SEED
from app.services.spatial_math import multipolygon_to_wkt, validate_multipolygon


async def seed_all_geography() -> tuple[int, int, int]:
    """Idempotently upsert all 25 Districts, MOH areas, and pilot GN divisions into PostGIS."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        for d in DISTRICTS_SEED:
            geom = d.geometry
            if not validate_multipolygon(geom):
                raise ValueError(f"Invalid geometry for district {d.code}")
            stmt = pg_insert(District).values(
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
                geom=multipolygon_to_wkt(geom),
                centroid=f"SRID=4326;POINT({d.centroid_lng} {d.centroid_lat})",
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[District.code],
                set_={
                    "name_en": stmt.excluded.name_en,
                    "name_si": stmt.excluded.name_si,
                    "name_ta": stmt.excluded.name_ta,
                    "population": stmt.excluded.population,
                    "area_km2": stmt.excluded.area_km2,
                    "urban_share_pct": stmt.excluded.urban_share_pct,
                    "geom": stmt.excluded.geom,
                    "centroid": stmt.excluded.centroid,
                },
            )
            await session.execute(stmt)

        for m in MOH_AREAS_SEED:
            geom = m.geometry
            if not validate_multipolygon(geom):
                raise ValueError(f"Invalid geometry for MOH area {m.code}")
            stmt = pg_insert(MohArea).values(
                code=m.code,
                district_code=m.district_code,
                name_en=m.name_en,
                name_si=m.name_si,
                name_ta=m.name_ta,
                is_cmc=m.is_cmc,
                population=m.population,
                geom=multipolygon_to_wkt(geom),
                centroid=f"SRID=4326;POINT({m.centroid_lng} {m.centroid_lat})",
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[MohArea.code],
                set_={
                    "name_en": stmt.excluded.name_en,
                    "name_si": stmt.excluded.name_si,
                    "name_ta": stmt.excluded.name_ta,
                    "is_cmc": stmt.excluded.is_cmc,
                    "population": stmt.excluded.population,
                    "geom": stmt.excluded.geom,
                    "centroid": stmt.excluded.centroid,
                },
            )
            await session.execute(stmt)

        for g in GN_DIVISIONS_SEED:
            geom = g.geometry
            if not validate_multipolygon(geom):
                raise ValueError(f"Invalid geometry for GN division {g.code}")
            stmt = pg_insert(GnDivision).values(
                code=g.code,
                moh_code=g.moh_code,
                district_code=g.district_code,
                name_en=g.name_en,
                name_si=g.name_si,
                name_ta=g.name_ta,
                population=g.population,
                geom=multipolygon_to_wkt(geom),
                centroid=f"SRID=4326;POINT({g.centroid_lng} {g.centroid_lat})",
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[GnDivision.code],
                set_={
                    "name_en": stmt.excluded.name_en,
                    "name_si": stmt.excluded.name_si,
                    "name_ta": stmt.excluded.name_ta,
                    "population": stmt.excluded.population,
                    "geom": stmt.excluded.geom,
                    "centroid": stmt.excluded.centroid,
                },
            )
            await session.execute(stmt)

        await session.commit()

    return len(DISTRICTS_SEED), len(MOH_AREAS_SEED), len(GN_DIVISIONS_SEED)


async def _main() -> None:
    try:
        districts, mohs, gns = await seed_all_geography()
        print(f"Seeded {districts} districts, {mohs} MOH areas, and {gns} pilot GN divisions.")
    finally:
        await close_database()


if __name__ == "__main__":
    asyncio.run(_main())
