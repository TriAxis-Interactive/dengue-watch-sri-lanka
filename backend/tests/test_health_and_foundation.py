from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.api import health as health_module
from app.core.config import Settings
from app.core.errors import PROBLEM_MEDIA_TYPE
from app.core.logging import scrub_pii
from app.main import create_app


async def test_liveness_and_security_headers(client: AsyncClient) -> None:
    response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "Dengue Watch Sri Lanka",
        "version": "0.1.0",
    }
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "default-src 'none'" in response.headers["content-security-policy"]
    assert response.headers["x-request-id"]


async def test_readiness_returns_200_when_dependencies_healthy(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        health_module,
        "check_database_health",
        AsyncMock(return_value=(True, "postgis:3.4")),
    )
    monkeypatch.setattr(
        health_module,
        "check_redis_health",
        AsyncMock(return_value=(True, "ok")),
    )
    monkeypatch.setattr(
        health_module,
        "check_storage_health",
        AsyncMock(return_value=(True, "bucket:dengue-watch-media-private")),
    )

    response = await client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert all(check["healthy"] is True for check in body["checks"].values())


async def test_readiness_returns_503_when_any_dependency_fails(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        health_module,
        "check_database_health",
        AsyncMock(return_value=(False, "unreachable:ConnectionRefusedError")),
    )
    monkeypatch.setattr(
        health_module,
        "check_redis_health",
        AsyncMock(return_value=(True, "ok")),
    )
    monkeypatch.setattr(
        health_module,
        "check_storage_health",
        AsyncMock(return_value=(True, "bucket:dengue-watch-media-private")),
    )

    response = await client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"]["healthy"] is False


async def test_system_info_and_deferred_feature_routes(client: AsyncClient) -> None:
    info_resp = await client.get("/api/v1/system/info")
    assert info_resp.status_code == 200
    assert info_resp.json()["supported_locales"] == ["si", "ta", "en"]
    assert info_resp.json()["features"] == {
        "ai_breeding_finder": False,
        "forecasting": False,
    }

    inspections_resp = await client.post("/api/v1/inspections")
    assert inspections_resp.status_code == 501
    assert inspections_resp.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)

    forecast_resp = await client.get("/api/v1/forecast")
    assert forecast_resp.status_code == 501
    assert forecast_resp.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)


async def test_rfc7807_error_hides_internal_stack_trace() -> None:
    app = create_app(settings_override=Settings(app_env="test", log_level="CRITICAL"))

    @app.get("/_test/boom")
    async def boom() -> None:
        raise RuntimeError("sensitive internal db connection string")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        response = await async_client.get("/_test/boom")

    assert response.status_code == 500
    assert response.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
    payload = response.json()
    assert payload["title"] == "Internal Server Error"
    assert "sensitive internal" not in payload["detail"]
    assert payload["request_id"]


def test_pii_log_scrubber_redacts_sri_lanka_phones_tokens_and_otps() -> None:
    sample = (
        "OTP otp=482910 sent to +94771234567 and 0719876543 "
        "auth=Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.signature123 "
        "url=https://s3.local/img.jpg?X-Amz-Signature=deadbeef12345"
    )
    cleaned = scrub_pii(sample)

    assert "482910" not in cleaned
    assert "+94771234567" not in cleaned
    assert "0719876543" not in cleaned
    assert "signature123" not in cleaned
    assert "deadbeef12345" not in cleaned
    assert "[REDACTED_PHONE]" in cleaned
    assert "[REDACTED_OTP]" in cleaned
    assert "[REDACTED_JWT]" in cleaned
    assert "[REDACTED_SIG]" in cleaned


def test_production_settings_reject_default_dev_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production")
