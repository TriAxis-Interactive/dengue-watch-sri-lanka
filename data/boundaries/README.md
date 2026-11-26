# Sri Lanka Administrative Boundaries (`data/boundaries/`)

This directory holds official open-data GeoJSON / Shapefile boundaries (SRID 4326 / WGS-84) from:

- **Survey Department of Sri Lanka** / **OCHA Humanitarian Data Exchange (HDX)** COD-AB datasets:
  - ADM2: 25 Administrative Districts (`LK-11` through `LK-92`)
  - MOH Divisions (including Colombo Municipal Council `MOH-LK11-CMC` mapped under `LK-11`)
  - ADM4: Grama Niladhari (GN) Divisions

## Seeding PostGIS

Run migrations and idempotently seed the canonical 25-district + pilot MOH/GN hierarchy:

```bash
cd backend
alembic upgrade head
python scripts/seed_geography.py
```

When production Survey Department high-resolution polygons are available, store raw files here (archived with SHA-256 provenance) and upsert through `seed_geography.py`. All polygons are validated by PostGIS `ST_IsValid(geom)` and `ST_SRID(geom) = 4326` database constraints.
