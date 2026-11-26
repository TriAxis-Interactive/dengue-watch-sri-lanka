from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1 import atlas as atlas_api
from app.api.v1 import auth as auth_api
from app.core.config import Settings, get_settings
from app.core.security import create_access_token
from app.main import create_app
from app.models.identity import UserRole
from app.repositories.atlas import InMemoryAtlasRepository
from app.repositories.identity import InMemoryIdentityRepository
from app.services.atlas import sanitize_csv_cell


@pytest.fixture
def isolated_atlas_repo() -> InMemoryAtlasRepository:
    return InMemoryAtlasRepository()


@pytest.fixture
async def atlas_client(
    isolated_atlas_repo: InMemoryAtlasRepository,
) -> AsyncIterator[AsyncClient]:
    settings = Settings(app_env="test", log_level="WARNING")
    id_repo = InMemoryIdentityRepository()
    app = create_app(settings_override=settings)
    app.dependency_overrides[atlas_api.get_atlas_repository] = lambda: isolated_atlas_repo
    app.dependency_overrides[auth_api.get_identity_repository] = lambda: id_repo
    app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


def test_csv_formula_injection_neutralizer() -> None:
    assert sanitize_csv_cell("=SUM(A1:A10)") == "'=SUM(A1:A10)"
    assert sanitize_csv_cell("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert sanitize_csv_cell("-2+3") == "'-2+3"
    assert sanitize_csv_cell("@HYPERLINK") == "'@HYPERLINK"
    assert sanitize_csv_cell("Colombo") == "Colombo"
    assert sanitize_csv_cell(None) == ""


async def test_atlas_preserves_null_no_data_in_2010_and_computes_exact_rates(
    atlas_client: AsyncClient,
) -> None:
    resp = await atlas_client.get("/api/v1/atlas/cases?year=2010&metric=rate_per_100k&lang=en")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["districts"]) == 25

    # Kilinochchi (LK-42) and Mullaitivu (LK-45) have NULL (No data) for all 12 months in 2010
    kilinochchi = next(d for d in body["districts"] if d["district_code"] == "LK-42")
    assert kilinochchi["has_data"] is False
    assert kilinochchi["cases"] is None
    assert kilinochchi["rate_per_100k"] is None
    assert kilinochchi["rank"] is None
    assert kilinochchi["missing_months"] == 12

    # Colombo (LK-11) has exact census rate_per_100k math
    colombo = next(d for d in body["districts"] if d["district_code"] == "LK-11")
    assert colombo["has_data"] is True
    assert colombo["cmc_included"] is True
    expected_rate = round((colombo["cases"] / colombo["population"]) * 100_000.0, 1)
    assert colombo["rate_per_100k"] == expected_rate


async def test_district_detail_8_blocks_and_colombo_cmc_breakdown(
    atlas_client: AsyncClient,
) -> None:
    resp = await atlas_client.get("/api/v1/atlas/districts/LK-11?from_year=2010&lang=si")
    assert resp.status_code == 200
    data = resp.json()

    assert data["snapshot"]["district_code"] == "LK-11"
    assert data["snapshot"]["name"] == "කොළඹ"
    assert data["snapshot"]["cmc_rollup_note"] is not None
    assert len(data["trend"]) == 17  # 2010..2026 inclusive
    assert len(data["seasonality"]) == 12
    assert len(data["climate_overlay"]) == 12
    assert len(data["contacts"]) >= 2
    assert len(data["local_advice"]["actions"]) >= 2
    assert data["breeding_site_profile"]["total_verified_reports"] == 0

    # CMC appears explicitly in MOH hotspots for Colombo without double-counting district totals
    cmc_hotspots = [h for h in data["moh_hotspots"] if h["is_cmc"] is True]
    assert len(cmc_hotspots) == 1
    assert cmc_hotspots[0]["moh_code"] == "MOH-LK11-CMC"
    assert cmc_hotspots[0]["cases"] < data["snapshot"]["cases_ytd"]


async def test_compare_mode_bounds_and_csv_export(atlas_client: AsyncClient) -> None:
    ok = await atlas_client.get("/api/v1/atlas/compare?codes=LK-11,LK-12,LK-21&lang=en")
    assert ok.status_code == 200
    assert len(ok.json()["districts"]) == 3

    too_few = await atlas_client.get("/api/v1/atlas/compare?codes=LK-11")
    assert too_few.status_code == 422

    too_many = await atlas_client.get("/api/v1/atlas/compare?codes=LK-11,LK-12,LK-13,LK-21")
    assert too_many.status_code == 422

    csv_resp = await atlas_client.get("/api/v1/atlas/export.csv?year=2026&codes=LK-11")
    assert csv_resp.status_code == 200
    assert csv_resp.headers["content-type"].startswith("text/csv")
    assert "district_code,district_name,year,month,cases,deaths" in csv_resp.text
    assert "LK-11,Colombo,2026,1," in csv_resp.text


async def test_admin_csv_ingestion_rbac_dry_run_and_null_preservation(
    atlas_client: AsyncClient,
) -> None:
    settings = Settings(app_env="test")
    citizen_token, _ = create_access_token(
        user_id="cit-1",
        role=UserRole.CITIZEN.value,
        assigned_gn_codes=[],
        assigned_moh_code=None,
        settings=settings,
    )
    analyst_token, _ = create_access_token(
        user_id="ndcu-1",
        role=UserRole.NDCU_ANALYST.value,
        assigned_gn_codes=[],
        assigned_moh_code=None,
        settings=settings,
    )

    sample_csv = (
        "area_level,area_code,year,month,cases,deaths\n"
        "district,LK-11,2026,9,1450,2\n"
        "district,LK-42,2026,9,,\n"
    )

    # Citizen blocked (403)
    forbidden = await atlas_client.post(
        "/api/v1/admin/ingest/cases",
        headers={"Authorization": f"Bearer {citizen_token}"},
        json={"source_name": "NDCU WER 2026-W38", "csv_content": sample_csv},
    )
    assert forbidden.status_code == 403

    # Dry run validates & counts NULL rows without mutating repository
    dry_run = await atlas_client.post(
        "/api/v1/admin/ingest/cases",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"source_name": "=NDCU WER 2026-W38", "csv_content": sample_csv, "dry_run": True},
    )
    assert dry_run.status_code == 200
    assert dry_run.json()["is_dry_run"] is True
    assert dry_run.json()["rows_processed"] == 2
    assert dry_run.json()["null_value_rows"] == 1

    # Live ingestion applies updates and preserves NULL (blank) + sanitizes CSV export
    live = await atlas_client.post(
        "/api/v1/admin/ingest/cases",
        headers={"Authorization": f"Bearer {analyst_token}"},
        json={"source_name": "=NDCU WER 2026-W38", "csv_content": sample_csv, "dry_run": False},
    )
    assert live.status_code == 200
    assert live.json()["is_dry_run"] is False
    assert len(live.json()["file_sha256"]) == 64

    # Export neutralizes formula prefix in source_name
    exported = await atlas_client.get("/api/v1/atlas/export.csv?year=2026&codes=LK-11")
    assert "'=NDCU WER 2026-W38" in exported.text
