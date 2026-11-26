from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import cast

from fastapi import status

from app.core.config import Settings
from app.core.errors import AppError
from app.core.rbac import AuthenticatedActor, assert_gn_access
from app.core.security import (
    compute_blind_index,
    create_access_token,
    decrypt_pii,
    encrypt_pii,
    generate_otp_code,
    generate_refresh_token,
    hash_ip,
    hash_otp,
    hash_refresh_token,
    mask_phone,
    normalize_sri_lanka_phone,
    verify_otp_hash,
)
from app.models.identity import UserRole
from app.repositories.geography import GeographyRepository
from app.repositories.identity import (
    AuditLogRecord,
    IdentityRepository,
    PhiAssignmentRecord,
    UserRecord,
)
from app.schemas.geography import SupportedLocale
from app.schemas.identity import (
    AuditLogEntryDTO,
    AuthTokenResponseDTO,
    OtpRequestResponseDTO,
    PdpaDeletionResponseDTO,
    PdpaExportDTO,
    PhiAssignmentDTO,
    PhiScopeCheckDTO,
    UpdateProfileDTO,
    UpdateUserRoleDTO,
    UserProfileDTO,
)
from app.services.sms import SmsProvider

OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 3
OTP_RATE_LIMIT_WINDOW_MINUTES = 10
OTP_RATE_LIMIT_MAX_REQUESTS = 3


class IdentityService:
    def __init__(
        self,
        *,
        identity_repo: IdentityRepository,
        geography_repo: GeographyRepository,
        sms_provider: SmsProvider,
        settings: Settings,
    ) -> None:
        self._repo = identity_repo
        self._geo = geography_repo
        self._sms = sms_provider
        self._settings = settings

    def _to_profile_dto(
        self,
        user: UserRecord,
        assignments: list[PhiAssignmentRecord],
    ) -> UserProfileDTO:
        masked: str | None = None
        if user.phone_ciphertext:
            decrypted = decrypt_pii(user.phone_ciphertext, settings=self._settings)
            masked = mask_phone(decrypted)
        lang = cast(
            SupportedLocale,
            user.preferred_lang if user.preferred_lang in {"si", "ta", "en"} else "en",
        )
        return UserProfileDTO(
            id=user.id,
            masked_phone=masked,
            display_name=user.display_name,
            role=user.role,
            preferred_lang=lang,
            home_gn_code=user.home_gn_code,
            assigned_moh_code=user.assigned_moh_code,
            assigned_gn_codes=sorted(a.gn_code for a in assignments),
            trust_score=user.trust_score,
            consent_version=user.consent_version,
            consent_at=user.consent_at,
            created_at=user.created_at,
        )

    @staticmethod
    def _to_audit_dto(record: AuditLogRecord) -> AuditLogEntryDTO:
        return AuditLogEntryDTO(
            id=record.id,
            actor_id=record.actor_id,
            actor_role=record.actor_role,
            action=record.action,
            resource_type=record.resource_type,
            resource_id=record.resource_id,
            request_id=record.request_id,
            metadata=record.metadata,
            created_at=record.created_at,
        )

    def _normalize_phone_or_422(self, raw_phone: str) -> str:
        try:
            return normalize_sri_lanka_phone(raw_phone)
        except ValueError as exc:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                title="Invalid Phone Number",
                detail=str(exc),
                error_type="https://denguewatch.lk/errors/invalid-phone",
            ) from exc

    async def request_otp(
        self,
        *,
        raw_phone: str,
        preferred_lang: SupportedLocale,
        client_ip: str | None,
        request_id: str | None,
    ) -> OtpRequestResponseDTO:
        phone_e164 = self._normalize_phone_or_422(raw_phone)
        blind_idx = compute_blind_index(phone_e164, settings=self._settings)

        window_start = datetime.now(UTC) - timedelta(minutes=OTP_RATE_LIMIT_WINDOW_MINUTES)
        recent_count = await self._repo.count_recent_otp_requests(blind_idx, since=window_start)
        if recent_count >= OTP_RATE_LIMIT_MAX_REQUESTS:
            await self._repo.append_audit_log(
                actor_id=None,
                actor_role=UserRole.PUBLIC.value,
                action="auth.otp.rate_limited",
                resource_type="otp_challenge",
                resource_id=None,
                ip_hash=hash_ip(client_ip, settings=self._settings),
                request_id=request_id,
                metadata={"window_minutes": OTP_RATE_LIMIT_WINDOW_MINUTES},
            )
            raise AppError(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                title="Too Many OTP Requests",
                detail=(
                    "Too many verification codes requested. "
                    "Please wait 10 minutes and try again."
                ),
                error_type="https://denguewatch.lk/errors/otp-rate-limited",
            )

        otp_code = generate_otp_code()
        salt = secrets.token_hex(16)
        code_hash = hash_otp(otp_code, salt)
        expires_at = datetime.now(UTC) + timedelta(seconds=OTP_TTL_SECONDS)

        challenge = await self._repo.create_otp_challenge(
            phone_blind_index=blind_idx,
            code_hash=code_hash,
            salt=salt,
            expires_at=expires_at,
        )
        await self._sms.send_otp(
            phone_e164=phone_e164,
            otp_code=otp_code,
            locale=preferred_lang,
        )
        await self._repo.append_audit_log(
            actor_id=None,
            actor_role=UserRole.PUBLIC.value,
            action="auth.otp.requested",
            resource_type="otp_challenge",
            resource_id=challenge.id,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={"locale": preferred_lang},
        )

        # Expose sandbox OTP in response ONLY during local development with sandbox SMS
        dev_otp = (
            otp_code
            if self._settings.app_env == "development"
            and self._settings.sms_provider == "sandbox"
            else None
        )
        return OtpRequestResponseDTO(
            expires_in_seconds=OTP_TTL_SECONDS,
            masked_phone=mask_phone(phone_e164) or "+94 7* *** ****",
            dev_sandbox_otp=dev_otp,
        )

    async def verify_otp(
        self,
        *,
        raw_phone: str,
        otp_code: str,
        preferred_lang: SupportedLocale,
        client_ip: str | None,
        request_id: str | None,
    ) -> tuple[AuthTokenResponseDTO, str]:
        phone_e164 = self._normalize_phone_or_422(raw_phone)
        blind_idx = compute_blind_index(phone_e164, settings=self._settings)
        now = datetime.now(UTC)

        challenge = await self._repo.get_latest_active_otp(blind_idx)
        if challenge is None or challenge.expires_at < now:
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="OTP Expired or Invalid",
                detail="The verification code is invalid or expired. Please request a new code.",
                error_type="https://denguewatch.lk/errors/otp-invalid",
            )

        if challenge.attempts >= OTP_MAX_ATTEMPTS:
            await self._repo.consume_otp(challenge.id, consumed_at=now)
            raise AppError(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                title="OTP Locked",
                detail="Maximum verification attempts exceeded. Please request a new code.",
                error_type="https://denguewatch.lk/errors/otp-locked",
            )

        if not verify_otp_hash(otp_code, challenge.salt, challenge.code_hash):
            attempts = await self._repo.increment_otp_attempts(challenge.id)
            if attempts >= OTP_MAX_ATTEMPTS:
                await self._repo.consume_otp(challenge.id, consumed_at=now)
            await self._repo.append_audit_log(
                actor_id=None,
                actor_role=UserRole.PUBLIC.value,
                action="auth.otp.failed",
                resource_type="otp_challenge",
                resource_id=challenge.id,
                ip_hash=hash_ip(client_ip, settings=self._settings),
                request_id=request_id,
                metadata={"attempts": attempts},
            )
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Invalid Verification Code",
                detail="Incorrect verification code. Please check the code and try again.",
                error_type="https://denguewatch.lk/errors/otp-invalid",
            )

        await self._repo.consume_otp(challenge.id, consumed_at=now)

        user = await self._repo.get_user_by_phone_index(blind_idx)
        is_new_user = False
        if user is None:
            user = await self._repo.create_user(
                phone_blind_index=blind_idx,
                phone_ciphertext=encrypt_pii(phone_e164, settings=self._settings),
                preferred_lang=preferred_lang,
                role=UserRole.CITIZEN,
            )
            is_new_user = True
        elif user.deleted_at is not None or user.is_suspended:
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                title="Account Unavailable",
                detail="This account is suspended or closed.",
                error_type="https://denguewatch.lk/errors/account-unavailable",
            )

        assignments = await self._repo.get_phi_assignments(user.id)
        access_token, expires_in = create_access_token(
            user_id=user.id,
            role=user.role.value,
            assigned_gn_codes=[a.gn_code for a in assignments],
            assigned_moh_code=user.assigned_moh_code,
            settings=self._settings,
        )

        raw_refresh = generate_refresh_token()
        family_id = str(uuid.uuid4())
        await self._repo.create_refresh_token(
            user_id=user.id,
            family_id=family_id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=now + timedelta(days=self._settings.jwt_refresh_token_expire_days),
        )

        await self._repo.append_audit_log(
            actor_id=user.id,
            actor_role=user.role.value,
            action="auth.otp.verified",
            resource_type="user",
            resource_id=user.id,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={"new_account": is_new_user},
        )

        response = AuthTokenResponseDTO(
            access_token=access_token,
            expires_in=expires_in,
            user=self._to_profile_dto(user, assignments),
        )
        return response, raw_refresh

    async def refresh_session(
        self,
        *,
        raw_refresh_token: str | None,
        client_ip: str | None,
        request_id: str | None,
    ) -> tuple[AuthTokenResponseDTO, str]:
        if not raw_refresh_token:
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Refresh Token Missing",
                detail="No active refresh token found. Please sign in again.",
                error_type="https://denguewatch.lk/errors/refresh-missing",
            )

        now = datetime.now(UTC)
        token_hash = hash_refresh_token(raw_refresh_token)
        existing = await self._repo.get_refresh_token_by_hash(token_hash)
        if existing is None:
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Invalid Refresh Token",
                detail="Refresh token is invalid. Please sign in again.",
                error_type="https://denguewatch.lk/errors/refresh-invalid",
            )

        # Reuse detection: if an already-rotated/revoked token is presented, nuke entire family
        if existing.revoked_at is not None:
            await self._repo.revoke_token_family(existing.family_id, revoked_at=now)
            await self._repo.append_audit_log(
                actor_id=existing.user_id,
                actor_role=UserRole.PUBLIC.value,
                action="auth.token.reuse_detected",
                resource_type="refresh_token_family",
                resource_id=existing.family_id,
                ip_hash=hash_ip(client_ip, settings=self._settings),
                request_id=request_id,
                metadata={"replayed_token_id": existing.id},
            )
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Session Revoked",
                detail="Suspicious token reuse detected. All sessions have been revoked.",
                error_type="https://denguewatch.lk/errors/token-reuse-detected",
            )

        if existing.expires_at < now:
            await self._repo.revoke_token_family(existing.family_id, revoked_at=now)
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Session Expired",
                detail="Your session has expired. Please sign in again.",
                error_type="https://denguewatch.lk/errors/refresh-expired",
            )

        user = await self._repo.get_user_by_id(existing.user_id)
        if user is None or user.deleted_at is not None or user.is_suspended:
            await self._repo.revoke_token_family(existing.family_id, revoked_at=now)
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Account Unavailable",
                detail="Account is no longer active.",
                error_type="https://denguewatch.lk/errors/account-unavailable",
            )

        new_raw_refresh = generate_refresh_token()
        new_record = await self._repo.create_refresh_token(
            user_id=user.id,
            family_id=existing.family_id,
            token_hash=hash_refresh_token(new_raw_refresh),
            expires_at=now + timedelta(days=self._settings.jwt_refresh_token_expire_days),
        )
        await self._repo.mark_refresh_token_rotated(
            existing.id, replaced_by_id=new_record.id, revoked_at=now
        )

        assignments = await self._repo.get_phi_assignments(user.id)
        access_token, expires_in = create_access_token(
            user_id=user.id,
            role=user.role.value,
            assigned_gn_codes=[a.gn_code for a in assignments],
            assigned_moh_code=user.assigned_moh_code,
            settings=self._settings,
        )

        response = AuthTokenResponseDTO(
            access_token=access_token,
            expires_in=expires_in,
            user=self._to_profile_dto(user, assignments),
        )
        return response, new_raw_refresh

    async def logout(
        self,
        *,
        raw_refresh_token: str | None,
        actor: AuthenticatedActor | None,
        client_ip: str | None,
        request_id: str | None,
    ) -> None:
        now = datetime.now(UTC)
        if raw_refresh_token:
            existing = await self._repo.get_refresh_token_by_hash(
                hash_refresh_token(raw_refresh_token)
            )
            if existing:
                await self._repo.revoke_token_family(existing.family_id, revoked_at=now)
        if actor is not None:
            await self._repo.append_audit_log(
                actor_id=actor.user_id,
                actor_role=actor.role.value,
                action="auth.logout",
                resource_type="user",
                resource_id=actor.user_id,
                ip_hash=hash_ip(client_ip, settings=self._settings),
                request_id=request_id,
            )

    async def get_profile(self, actor: AuthenticatedActor) -> UserProfileDTO:
        user = await self._get_active_user_or_401(actor.user_id)
        assignments = await self._repo.get_phi_assignments(user.id)
        return self._to_profile_dto(user, assignments)

    async def update_profile(
        self,
        *,
        actor: AuthenticatedActor,
        payload: UpdateProfileDTO,
        client_ip: str | None,
        request_id: str | None,
    ) -> UserProfileDTO:
        user = await self._get_active_user_or_401(actor.user_id)
        changed_fields: list[str] = []

        if payload.display_name is not None:
            user.display_name = payload.display_name.strip()
            changed_fields.append("display_name")

        if payload.preferred_lang is not None:
            user.preferred_lang = payload.preferred_lang
            changed_fields.append("preferred_lang")

        if payload.home_gn_code is not None:
            valid_gns = {g.code for g in await self._geo.list_gn_divisions()}
            normalized_gn = payload.home_gn_code.upper()
            if normalized_gn not in valid_gns:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Invalid GN Division",
                    detail=f"GN division '{payload.home_gn_code}' was not found.",
                    error_type="https://denguewatch.lk/errors/invalid-gn-code",
                )
            user.home_gn_code = normalized_gn
            changed_fields.append("home_gn_code")

        if payload.accept_consent_version is not None:
            user.consent_version = payload.accept_consent_version
            user.consent_at = datetime.now(UTC)
            changed_fields.append("consent")
            await self._repo.append_audit_log(
                actor_id=user.id,
                actor_role=user.role.value,
                action="user.consent.accepted",
                resource_type="user",
                resource_id=user.id,
                ip_hash=hash_ip(client_ip, settings=self._settings),
                request_id=request_id,
                metadata={"consent_version": payload.accept_consent_version},
            )

        await self._repo.save_user(user)
        if changed_fields:
            await self._repo.append_audit_log(
                actor_id=user.id,
                actor_role=user.role.value,
                action="user.profile.updated",
                resource_type="user",
                resource_id=user.id,
                ip_hash=hash_ip(client_ip, settings=self._settings),
                request_id=request_id,
                metadata={"fields": changed_fields},
            )

        assignments = await self._repo.get_phi_assignments(user.id)
        return self._to_profile_dto(user, assignments)

    async def export_pdpa_data(
        self,
        *,
        actor: AuthenticatedActor,
        client_ip: str | None,
        request_id: str | None,
    ) -> PdpaExportDTO:
        user = await self._get_active_user_or_401(actor.user_id)
        assignments = await self._repo.get_phi_assignments(user.id)
        decrypted_phone = (
            decrypt_pii(user.phone_ciphertext, settings=self._settings)
            if user.phone_ciphertext
            else None
        )
        await self._repo.append_audit_log(
            actor_id=user.id,
            actor_role=user.role.value,
            action="user.pdpa.exported",
            resource_type="user",
            resource_id=user.id,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
        )
        own_audits = await self._repo.list_audit_logs(actor_id=user.id, limit=200)
        return PdpaExportDTO(
            exported_at=datetime.now(UTC),
            phone_e164=decrypted_phone,
            profile=self._to_profile_dto(user, assignments),
            phi_assignments=[
                PhiAssignmentDTO(
                    gn_code=a.gn_code,
                    moh_code=a.moh_code,
                    is_primary=a.is_primary,
                )
                for a in assignments
            ],
            audit_events=[self._to_audit_dto(e) for e in own_audits],
        )

    async def delete_pdpa_account(
        self,
        *,
        actor: AuthenticatedActor,
        client_ip: str | None,
        request_id: str | None,
    ) -> PdpaDeletionResponseDTO:
        user = await self._get_active_user_or_401(actor.user_id)
        now = datetime.now(UTC)

        # Wipe personal identifiers while retaining anonymized UUID for legal-hold & aggregate FK
        user.phone_blind_index = None
        user.phone_ciphertext = None
        user.display_name = None
        user.home_gn_code = None
        user.deleted_at = now
        await self._repo.save_user(user)
        await self._repo.replace_phi_assignments(user.id, [])
        await self._repo.revoke_all_user_tokens(user.id, revoked_at=now)

        await self._repo.append_audit_log(
            actor_id=user.id,
            actor_role=user.role.value,
            action="user.pdpa.deleted",
            resource_type="user",
            resource_id=user.id,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={"pii_wiped": True},
        )
        return PdpaDeletionResponseDTO(
            user_id=user.id,
            deleted_at=now,
            note=(
                "Your personal phone number, display name, and sessions have been permanently "
                "erased in accordance with Sri Lanka PDPA Act No. 9 of 2022. Anonymized "
                "aggregate health metrics and records under active legal hold remain preserved."
            ),
        )

    async def update_user_role_and_scope(
        self,
        *,
        admin_actor: AuthenticatedActor,
        target_user_id: str,
        payload: UpdateUserRoleDTO,
        client_ip: str | None,
        request_id: str | None,
    ) -> UserProfileDTO:
        target = await self._repo.get_user_by_id(target_user_id)
        if target is None or target.deleted_at is not None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                title="User Not Found",
                detail="Target user account does not exist.",
                error_type="https://denguewatch.lk/errors/user-not-found",
            )

        gn_catalog = {g.code: g for g in await self._geo.list_gn_divisions()}
        moh_catalog = {m.code for m in await self._geo.list_moh_areas()}

        if payload.assigned_moh_code is not None:
            normalized_moh = payload.assigned_moh_code.upper()
            if normalized_moh not in moh_catalog:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Invalid MOH Area",
                    detail=f"MOH area '{payload.assigned_moh_code}' does not exist.",
                    error_type="https://denguewatch.lk/errors/invalid-moh-code",
                )
            target.assigned_moh_code = normalized_moh
        else:
            target.assigned_moh_code = None

        assignments: list[PhiAssignmentRecord] = []
        for raw_gn in payload.assigned_gn_codes:
            normalized_gn = raw_gn.upper()
            gn_record = gn_catalog.get(normalized_gn)
            if gn_record is None:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    title="Invalid GN Division",
                    detail=f"GN division '{raw_gn}' does not exist.",
                    error_type="https://denguewatch.lk/errors/invalid-gn-code",
                )
            assignments.append(
                PhiAssignmentRecord(
                    user_id=target.id,
                    gn_code=gn_record.code,
                    moh_code=gn_record.moh_code,
                    is_primary=True,
                )
            )

        target.role = payload.role
        if payload.is_suspended is not None:
            target.is_suspended = payload.is_suspended
            if target.is_suspended:
                await self._repo.revoke_all_user_tokens(target.id, revoked_at=datetime.now(UTC))

        await self._repo.save_user(target)
        saved_assignments = await self._repo.replace_phi_assignments(target.id, assignments)

        await self._repo.append_audit_log(
            actor_id=admin_actor.user_id,
            actor_role=admin_actor.role.value,
            action="rbac.role.updated",
            resource_type="user",
            resource_id=target.id,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={
                "new_role": target.role.value,
                "assigned_moh_code": target.assigned_moh_code,
                "assigned_gn_codes": [a.gn_code for a in saved_assignments],
                "is_suspended": target.is_suspended,
            },
        )
        return self._to_profile_dto(target, saved_assignments)

    async def verify_phi_scope(
        self,
        *,
        actor: AuthenticatedActor,
        gn_code: str | None,
    ) -> PhiScopeCheckDTO:
        verified_gn: str | None = None
        if gn_code is not None:
            gn_catalog = {g.code: g for g in await self._geo.list_gn_divisions()}
            normalized_gn = gn_code.upper()
            gn_record = gn_catalog.get(normalized_gn)
            if gn_record is None:
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    title="GN Division Not Found",
                    detail=f"GN division '{gn_code}' does not exist.",
                    error_type="https://denguewatch.lk/errors/gn-not-found",
                )
            assert_gn_access(actor, gn_code=gn_record.code, moh_code=gn_record.moh_code)
            verified_gn = gn_record.code

        return PhiScopeCheckDTO(
            actor_id=actor.user_id,
            role=actor.role,
            assigned_moh_code=actor.assigned_moh_code,
            assigned_gn_codes=sorted(actor.assigned_gn_codes),
            verified_gn_code=verified_gn,
        )

    async def list_audit_logs(
        self,
        *,
        actor: AuthenticatedActor,
        limit: int,
        client_ip: str | None,
        request_id: str | None,
    ) -> list[AuditLogEntryDTO]:
        await self._repo.append_audit_log(
            actor_id=actor.user_id,
            actor_role=actor.role.value,
            action="audit.logs.viewed",
            resource_type="audit_log",
            resource_id=None,
            ip_hash=hash_ip(client_ip, settings=self._settings),
            request_id=request_id,
            metadata={"limit": limit},
        )
        records = await self._repo.list_audit_logs(limit=limit)
        return [self._to_audit_dto(r) for r in records]

    async def _get_active_user_or_401(self, user_id: str) -> UserRecord:
        user = await self._repo.get_user_by_id(user_id)
        if user is None or user.deleted_at is not None or user.is_suspended:
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Account Inactive",
                detail="This user account is no longer active.",
                error_type="https://denguewatch.lk/errors/account-inactive",
            )
        return user
