from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1 import auth as auth_api
from app.core.config import Settings, get_settings
from app.core.security import (
    compute_blind_index,
    create_access_token,
    decrypt_pii,
    encrypt_pii,
    normalize_sri_lanka_phone,
)
from app.main import create_app
from app.models.identity import UserRole
from app.repositories.identity import InMemoryIdentityRepository
from app.schemas.identity import CURRENT_CONSENT_VERSION
from app.services.sms import SandboxSmsProvider


@pytest.fixture
def isolated_identity_repo() -> InMemoryIdentityRepository:
    return InMemoryIdentityRepository()


@pytest.fixture
def isolated_sms_provider() -> SandboxSmsProvider:
    return SandboxSmsProvider()


@pytest.fixture
async def auth_client(
    isolated_identity_repo: InMemoryIdentityRepository,
    isolated_sms_provider: SandboxSmsProvider,
) -> AsyncIterator[AsyncClient]:
    settings = Settings(app_env="test", log_level="WARNING")
    app = create_app(settings_override=settings)
    app.dependency_overrides[auth_api.get_identity_repository] = lambda: isolated_identity_repo
    app.dependency_overrides[auth_api.get_sms_provider] = lambda: isolated_sms_provider
    app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


def test_phone_normalization_and_aes256_blind_index() -> None:
    assert normalize_sri_lanka_phone("077-123 4567") == "+94771234567"
    assert normalize_sri_lanka_phone("+94 71 987 6543") == "+94719876543"
    assert normalize_sri_lanka_phone("94761112222") == "+94761112222"

    with pytest.raises(ValueError):
        normalize_sri_lanka_phone("0112345678")  # Landline, not mobile

    settings = Settings(app_env="test")
    c1 = encrypt_pii("+94771234567", settings=settings)
    c2 = encrypt_pii("+94771234567", settings=settings)
    assert c1 != c2  # Random 96-bit AES-GCM nonce
    assert decrypt_pii(c1, settings=settings) == "+94771234567"
    assert compute_blind_index("+94771234567", settings=settings) == compute_blind_index(
        "+94771234567", settings=settings
    )


async def _sign_in_citizen(
    client: AsyncClient, sms: SandboxSmsProvider, phone: str
) -> tuple[str, str, dict[str, object]]:
    req = await client.post(
        "/api/v1/auth/otp/request",
        json={"phone": phone, "preferred_lang": "si"},
    )
    assert req.status_code == 200
    assert req.json()["dev_sandbox_otp"] is None  # Never exposed outside APP_ENV=development

    canonical = normalize_sri_lanka_phone(phone)
    otp_code = sms.latest_otp_for(canonical)
    assert otp_code is not None

    verify = await client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": phone, "otp_code": otp_code, "preferred_lang": "si"},
    )
    assert verify.status_code == 200
    cookie = verify.cookies.get(auth_api.REFRESH_COOKIE_NAME)
    assert cookie is not None
    body = verify.json()
    return str(body["access_token"]), cookie, body["user"]


async def test_otp_rate_limit_and_brute_force_lockout(
    auth_client: AsyncClient,
    isolated_sms_provider: SandboxSmsProvider,
) -> None:
    phone = "0771002001"
    for _ in range(3):
        res = await auth_client.post("/api/v1/auth/otp/request", json={"phone": phone})
        assert res.status_code == 200

    # 4th OTP request within 10-min window is rate-limited
    rate_limited = await auth_client.post("/api/v1/auth/otp/request", json={"phone": phone})
    assert rate_limited.status_code == 429

    # 3 wrong attempts consume/lock the OTP
    for _ in range(3):
        bad = await auth_client.post(
            "/api/v1/auth/otp/verify", json={"phone": phone, "otp_code": "000000"}
        )
        assert bad.status_code == 401

    # Even the real OTP fails now that the challenge was consumed on 3rd failure
    real_otp = isolated_sms_provider.latest_otp_for("+94771002001")
    assert real_otp is not None
    locked = await auth_client.post(
        "/api/v1/auth/otp/verify", json={"phone": phone, "otp_code": real_otp}
    )
    assert locked.status_code == 401


async def test_refresh_token_rotation_and_reuse_detection(
    auth_client: AsyncClient,
    isolated_sms_provider: SandboxSmsProvider,
    isolated_identity_repo: InMemoryIdentityRepository,
) -> None:
    _access1, refresh1, _user = await _sign_in_citizen(
        auth_client, isolated_sms_provider, "0772003002"
    )

    # Legitimate rotation succeeds and issues refresh2
    rotated = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh1},
    )
    assert rotated.status_code == 200
    refresh2 = rotated.cookies.get(auth_api.REFRESH_COOKIE_NAME)
    assert refresh2 is not None and refresh2 != refresh1

    # Attacker replays already-rotated refresh1 from a separate client/cookie state
    auth_client.cookies.clear()
    replay = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh1},
    )
    assert replay.status_code == 401

    # Victim's newer refresh2 is now revoked too
    auth_client.cookies.clear()
    after_compromise = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh2},
    )
    assert after_compromise.status_code == 401

    logs = await isolated_identity_repo.list_audit_logs(limit=20)
    assert any(entry.action == "auth.token.reuse_detected" for entry in logs)


async def test_rbac_and_strict_gn_moh_isolation_prevents_idor(
    auth_client: AsyncClient,
    isolated_sms_provider: SandboxSmsProvider,
    isolated_identity_repo: InMemoryIdentityRepository,
) -> None:
    citizen_token, _cookie, citizen_user = await _sign_in_citizen(
        auth_client, isolated_sms_provider, "0773004003"
    )
    citizen_headers = {"Authorization": f"Bearer {citizen_token}"}

    # Citizen cannot access admin audit logs, role updates, or PHI scope
    audit_res = await auth_client.get("/api/v1/admin/audit-logs", headers=citizen_headers)
    assert audit_res.status_code == 403
    scope_res = await auth_client.get("/api/v1/phi/scope", headers=citizen_headers)
    assert scope_res.status_code == 403
    assert (
        await auth_client.patch(
            f"/api/v1/admin/users/{citizen_user['id']}/role",
            headers=citizen_headers,
            json={"role": "sys_admin"},
        )
    ).status_code == 403

    # Bootstrap a sys_admin token to promote citizen -> PHI scoped strictly to GN-LK11-524A
    settings = Settings(app_env="test")
    admin_token, _ = create_access_token(
        user_id="sys-admin-001",
        role=UserRole.SYS_ADMIN.value,
        assigned_gn_codes=[],
        assigned_moh_code=None,
        settings=settings,
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    promote = await auth_client.patch(
        f"/api/v1/admin/users/{citizen_user['id']}/role",
        headers=admin_headers,
        json={
            "role": "phi",
            "assigned_moh_code": "MOH-LK11-MAHARAGAMA",
            "assigned_gn_codes": ["GN-LK11-524A"],
        },
    )
    assert promote.status_code == 200
    assert promote.json()["assigned_gn_codes"] == ["GN-LK11-524A"]

    # Mint PHI token reflecting updated GN scope
    phi_token, _ = create_access_token(
        user_id=str(citizen_user["id"]),
        role=UserRole.PHI.value,
        assigned_gn_codes=["GN-LK11-524A"],
        assigned_moh_code="MOH-LK11-MAHARAGAMA",
        settings=settings,
    )
    phi_headers = {"Authorization": f"Bearer {phi_token}"}

    # PHI allowed on assigned GN-LK11-524A
    allowed = await auth_client.get(
        "/api/v1/phi/scope?gn_code=GN-LK11-524A", headers=phi_headers
    )
    assert allowed.status_code == 200
    assert allowed.json()["verified_gn_code"] == "GN-LK11-524A"

    # PHI BLOCKED (403) on another GN division (anti-IDOR)
    forbidden = await auth_client.get(
        "/api/v1/phi/scope?gn_code=GN-LK11-CMC-01", headers=phi_headers
    )
    assert forbidden.status_code == 403

    # MOH Admin scoped to MOH-LK11-MAHARAGAMA can access 524A & 524B, blocked on CMC-01
    moh_token, _ = create_access_token(
        user_id="moh-admin-001",
        role=UserRole.MOH_ADMIN.value,
        assigned_gn_codes=[],
        assigned_moh_code="MOH-LK11-MAHARAGAMA",
        settings=settings,
    )
    moh_headers = {"Authorization": f"Bearer {moh_token}"}
    assert (
        await auth_client.get("/api/v1/phi/scope?gn_code=GN-LK11-524B", headers=moh_headers)
    ).status_code == 200
    assert (
        await auth_client.get("/api/v1/phi/scope?gn_code=GN-LK11-CMC-01", headers=moh_headers)
    ).status_code == 403

    # Sys Admin can read immutable audit logs
    audits = await auth_client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert audits.status_code == 200
    actions = {item["action"] for item in audits.json()}
    assert "rbac.role.updated" in actions
    assert "audit.logs.viewed" in actions


async def test_pdpa_consent_export_and_account_deletion_erases_pii(
    auth_client: AsyncClient,
    isolated_sms_provider: SandboxSmsProvider,
    isolated_identity_repo: InMemoryIdentityRepository,
) -> None:
    access_token, refresh_cookie, user = await _sign_in_citizen(
        auth_client, isolated_sms_provider, "0774005004"
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Update profile & accept PDPA consent
    patch_res = await auth_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "display_name": "Nimal Perera",
            "preferred_lang": "si",
            "home_gn_code": "GN-LK11-524A",
            "accept_consent_version": CURRENT_CONSENT_VERSION,
        },
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["consent_version"] == CURRENT_CONSENT_VERSION
    assert patch_res.json()["home_gn_code"] == "GN-LK11-524A"

    # PDPA Self-Service Data Export returns decrypted phone to the subject
    export_res = await auth_client.get("/api/v1/users/me/export", headers=headers)
    assert export_res.status_code == 200
    export_data = export_res.json()
    assert export_data["phone_e164"] == "+94774005004"
    assert export_data["profile"]["display_name"] == "Nimal Perera"
    assert len(export_data["audit_events"]) >= 2

    # PDPA Account Deletion wipes all PII and revokes sessions
    del_res = await auth_client.delete("/api/v1/users/me", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Stored user row has zero recoverable PII
    stored = await isolated_identity_repo.get_user_by_id(str(user["id"]))
    assert stored is not None
    assert stored.phone_blind_index is None
    assert stored.phone_ciphertext is None
    assert stored.display_name is None
    assert stored.deleted_at is not None

    # Existing tokens can no longer access profile or refresh
    assert (await auth_client.get("/api/v1/users/me", headers=headers)).status_code == 401
    assert (
        await auth_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_cookie})
    ).status_code == 401
