from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.services.geography_seed import DISTRICTS_SEED, GN_DIVISIONS_SEED, MOH_AREAS_SEED
from app.services.spatial_math import multipolygon_to_wkt, validate_multipolygon


def test_seed_geometries_are_valid_wgs84_multipolygons() -> None:
    assert len(DISTRICTS_SEED) == 25
    district_codes = {d.code for d in DISTRICTS_SEED}
    assert len(district_codes) == 25

    for district in DISTRICTS_SEED:
        assert validate_multipolygon(district.geometry) is True
        assert multipolygon_to_wkt(district.geometry).startswith("SRID=4326;MULTIPOLYGON(")

    for moh in MOH_AREAS_SEED:
        assert moh.district_code in district_codes
        assert validate_multipolygon(moh.geometry) is True

    moh_codes = {m.code for m in MOH_AREAS_SEED}
    for gn in GN_DIVISIONS_SEED:
        assert gn.district_code in district_codes
        assert gn.moh_code in moh_codes
        assert validate_multipolygon(gn.geometry) is True


async def test_list_25_districts_trilingual(client: AsyncClient) -> None:
    en_resp = await client.get("/api/v1/geography/districts?lang=en")
    assert en_resp.status_code == 200
    districts_en = en_resp.json()
    assert len(districts_en) == 25
    colombo_en = next(d for d in districts_en if d["code"] == "LK-11")
    assert colombo_en["name"] == "Colombo"
    assert colombo_en["province_name"] == "Western"

    si_resp = await client.get("/api/v1/geography/districts?lang=si")
    colombo_si = next(d for d in si_resp.json() if d["code"] == "LK-11")
    assert colombo_si["name"] == "කොළඹ"

    ta_resp = await client.get(
        "/api/v1/geography/districts", headers={"Accept-Language": "ta-LK,ta;q=0.9"}
    )
    colombo_ta = next(d for d in ta_resp.json() if d["code"] == "LK-11")
    assert colombo_ta["name"] == "கொழும்பு"


async def test_colombo_detail_includes_cmc_rollup_note(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/geography/districts/LK-11?lang=en")
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == "LK-11"
    assert data["cmc_rollup_note"] is not None
    cmc_areas = [m for m in data["moh_areas"] if m["is_cmc"] is True]
    assert len(cmc_areas) == 1
    assert cmc_areas[0]["code"] == "MOH-LK11-CMC"

    not_found = await client.get("/api/v1/geography/districts/LK-99")
    assert not_found.status_code == 404


async def test_boundaries_geojson_and_etag_304(client: AsyncClient) -> None:
    first = await client.get("/api/v1/geography/boundaries?level=district&lang=en")
    assert first.status_code == 200
    etag = first.headers.get("etag")
    assert etag is not None
    payload = first.json()
    assert payload["type"] == "FeatureCollection"
    assert payload["feature_count"] == 25

    second = await client.get(
        "/api/v1/geography/boundaries?level=district&lang=en",
        headers={"If-None-Match": etag},
    )
    assert second.status_code == 304

    gn_resp = await client.get(
        "/api/v1/geography/boundaries?level=gn&parent_code=MOH-LK11-MAHARAGAMA"
    )
    assert gn_resp.status_code == 200
    assert gn_resp.json()["feature_count"] == 2


@pytest.mark.parametrize(
    ("lat", "lng", "expected_district", "expected_moh", "expected_gn"),
    [
        # Maharagama Central (Pilot GN)
        (6.8480, 79.9265, "LK-11", "MOH-LK11-MAHARAGAMA", "GN-LK11-524A"),
        # Cinnamon Gardens (Colombo CMC)
        (6.9120, 79.8640, "LK-11", "MOH-LK11-CMC", "GN-LK11-CMC-01"),
        # Gampaha Town
        (7.0873, 80.0144, "LK-12", "MOH-LK12-GAMPAHA", "GN-LK12-GAM-01"),
        # Kandy City
        (7.2906, 80.6337, "LK-21", "MOH-LK21-KANDY-MC", None),
        # Jaffna Town
        (9.6615, 80.0255, "LK-41", "MOH-LK41-JAFFNA", None),
    ],
)
async def test_resolve_known_sri_lanka_coordinates(
    client: AsyncClient,
    lat: float,
    lng: float,
    expected_district: str,
    expected_moh: str | None,
    expected_gn: str | None,
) -> None:
    resp = await client.get(f"/api/v1/geography/resolve?lat={lat}&lng={lng}&lang=en")
    assert resp.status_code == 200
    data = resp.json()
    assert data["within_sri_lanka"] is True
    assert data["district"]["code"] == expected_district
    if expected_moh:
        assert data["moh_area"]["code"] == expected_moh
    if expected_gn:
        assert data["gn_division"]["code"] == expected_gn


@pytest.mark.parametrize(
    ("lat", "lng"),
    [
        (0.0, 0.0),          # Gulf of Guinea
        (51.5074, -0.1278),  # London
        (6.50, 78.50),       # Indian Ocean west of Sri Lanka
        (9.90, 81.90),       # Bay of Bengal northeast of Sri Lanka
    ],
)
async def test_resolve_rejects_ocean_and_foreign_coordinates(
    client: AsyncClient, lat: float, lng: float
) -> None:
    resp = await client.get(f"/api/v1/geography/resolve?lat={lat}&lng={lng}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["within_sri_lanka"] is False
    assert data["district"] is None
    assert data["moh_area"] is None
    assert data["gn_division"] is None
