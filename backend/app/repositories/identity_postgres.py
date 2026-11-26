from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import AuditLog, OtpCode, PhiAssignment, RefreshToken, User, UserRole
from app.repositories.identity import (
    AuditLogRecord,
    OtpChallengeRecord,
    PhiAssignmentRecord,
    RefreshTokenRecord,
    UserRecord,
)


def _to_user_record(row: User) -> UserRecord:
    return UserRecord(
        id=row.id,
        phone_blind_index=row.phone_blind_index,
        phone_ciphertext=row.phone_ciphertext,
        display_name=row.display_name,
        role=UserRole(row.role),
        preferred_lang=row.preferred_lang,
        home_gn_code=row.home_gn_code,
        assigned_moh_code=row.assigned_moh_code,
        trust_score=row.trust_score,
        is_suspended=row.is_suspended,
        consent_version=row.consent_version,
        consent_at=row.consent_at,
        deleted_at=row.deleted_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class PostgresIdentityRepository:
    """Async SQLAlchemy 2 repository persisting identity, tokens, RBAC, and audit logs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_recent_otp_requests(
        self, phone_blind_index: str, *, since: datetime
    ) -> int:
        stmt = select(func.count(OtpCode.id)).where(
            OtpCode.phone_blind_index == phone_blind_index,
            OtpCode.created_at >= since,
        )
        result = await self._session.execute(stmt)
        return int(result.scalar_one() or 0)

    async def create_otp_challenge(
        self,
        *,
        phone_blind_index: str,
        code_hash: str,
        salt: str,
        expires_at: datetime,
    ) -> OtpChallengeRecord:
        now = datetime.now(UTC)
        row = OtpCode(
            id=str(uuid.uuid4()),
            phone_blind_index=phone_blind_index,
            code_hash=code_hash,
            salt=salt,
            attempts=0,
            expires_at=expires_at,
            consumed_at=None,
            created_at=now,
        )
        self._session.add(row)
        await self._session.commit()
        return OtpChallengeRecord(
            id=row.id,
            phone_blind_index=row.phone_blind_index,
            code_hash=row.code_hash,
            salt=row.salt,
            attempts=row.attempts,
            expires_at=row.expires_at,
            consumed_at=row.consumed_at,
            created_at=row.created_at,
        )

    async def get_latest_active_otp(
        self, phone_blind_index: str
    ) -> OtpChallengeRecord | None:
        stmt = (
            select(OtpCode)
            .where(
                OtpCode.phone_blind_index == phone_blind_index,
                OtpCode.consumed_at.is_(None),
            )
            .order_by(OtpCode.created_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return OtpChallengeRecord(
            id=row.id,
            phone_blind_index=row.phone_blind_index,
            code_hash=row.code_hash,
            salt=row.salt,
            attempts=row.attempts,
            expires_at=row.expires_at,
            consumed_at=row.consumed_at,
            created_at=row.created_at,
        )

    async def increment_otp_attempts(self, otp_id: str) -> int:
        stmt = (
            update(OtpCode)
            .where(OtpCode.id == otp_id)
            .values(attempts=OtpCode.attempts + 1)
            .returning(OtpCode.attempts)
        )
        result = await self._session.execute(stmt)
        await self._session.commit()
        val = result.scalar_one_or_none()
        return int(val or 0)

    async def consume_otp(self, otp_id: str, *, consumed_at: datetime) -> None:
        stmt = update(OtpCode).where(OtpCode.id == otp_id).values(consumed_at=consumed_at)
        await self._session.execute(stmt)
        await self._session.commit()

    async def get_user_by_id(self, user_id: str) -> UserRecord | None:
        row = await self._session.get(User, user_id)
        return _to_user_record(row) if row is not None else None

    async def get_user_by_phone_index(self, phone_blind_index: str) -> UserRecord | None:
        stmt = select(User).where(User.phone_blind_index == phone_blind_index).limit(1)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_user_record(row) if row is not None else None

    async def create_user(
        self,
        *,
        phone_blind_index: str,
        phone_ciphertext: str,
        preferred_lang: str,
        role: UserRole = UserRole.CITIZEN,
    ) -> UserRecord:
        now = datetime.now(UTC)
        row = User(
            id=str(uuid.uuid4()),
            phone_blind_index=phone_blind_index,
            phone_ciphertext=phone_ciphertext,
            display_name=None,
            role=role.value,
            preferred_lang=preferred_lang,
            home_gn_code=None,
            assigned_moh_code=None,
            trust_score=0.5,
            is_suspended=False,
            consent_version=None,
            consent_at=None,
            deleted_at=None,
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        await self._session.commit()
        return _to_user_record(row)

    async def save_user(self, user: UserRecord) -> UserRecord:
        row = await self._session.get(User, user.id)
        if row is None:
            raise ValueError(f"User {user.id} does not exist")
        row.phone_blind_index = user.phone_blind_index
        row.phone_ciphertext = user.phone_ciphertext
        row.display_name = user.display_name
        row.role = user.role.value
        row.preferred_lang = user.preferred_lang
        row.home_gn_code = user.home_gn_code
        row.assigned_moh_code = user.assigned_moh_code
        row.trust_score = user.trust_score
        row.is_suspended = user.is_suspended
        row.consent_version = user.consent_version
        row.consent_at = user.consent_at
        row.deleted_at = user.deleted_at
        row.updated_at = datetime.now(UTC)
        await self._session.commit()
        return _to_user_record(row)

    async def get_phi_assignments(self, user_id: str) -> list[PhiAssignmentRecord]:
        stmt = select(PhiAssignment).where(PhiAssignment.user_id == user_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            PhiAssignmentRecord(
                user_id=r.user_id,
                gn_code=r.gn_code,
                moh_code=r.moh_code,
                is_primary=r.is_primary,
            )
            for r in rows
        ]

    async def replace_phi_assignments(
        self, user_id: str, assignments: list[PhiAssignmentRecord]
    ) -> list[PhiAssignmentRecord]:
        await self._session.execute(
            delete(PhiAssignment).where(PhiAssignment.user_id == user_id)
        )
        for item in assignments:
            self._session.add(
                PhiAssignment(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    gn_code=item.gn_code,
                    moh_code=item.moh_code,
                    is_primary=item.is_primary,
                )
            )
        await self._session.commit()
        return list(assignments)

    async def create_refresh_token(
        self,
        *,
        user_id: str,
        family_id: str,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshTokenRecord:
        now = datetime.now(UTC)
        row = RefreshToken(
            id=str(uuid.uuid4()),
            user_id=user_id,
            family_id=family_id,
            token_hash=token_hash,
            expires_at=expires_at,
            revoked_at=None,
            replaced_by_id=None,
            created_at=now,
        )
        self._session.add(row)
        await self._session.commit()
        return RefreshTokenRecord(
            id=row.id,
            user_id=row.user_id,
            family_id=row.family_id,
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
            replaced_by_id=row.replaced_by_id,
            created_at=row.created_at,
        )

    async def get_refresh_token_by_hash(self, token_hash: str) -> RefreshTokenRecord | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash).limit(1)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return RefreshTokenRecord(
            id=row.id,
            user_id=row.user_id,
            family_id=row.family_id,
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
            replaced_by_id=row.replaced_by_id,
            created_at=row.created_at,
        )

    async def mark_refresh_token_rotated(
        self, token_id: str, *, replaced_by_id: str, revoked_at: datetime
    ) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.id == token_id)
            .values(replaced_by_id=replaced_by_id, revoked_at=revoked_at)
        )
        await self._session.execute(stmt)
        await self._session.commit()

    async def revoke_token_family(self, family_id: str, *, revoked_at: datetime) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        await self._session.execute(stmt)
        await self._session.commit()

    async def revoke_all_user_tokens(self, user_id: str, *, revoked_at: datetime) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        await self._session.execute(stmt)
        await self._session.commit()

    async def append_audit_log(
        self,
        *,
        actor_id: str | None,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: str | None,
        ip_hash: str | None,
        request_id: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLogRecord:
        now = datetime.now(UTC)
        row = AuditLog(
            id=str(uuid.uuid4()),
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_hash=ip_hash,
            request_id=request_id,
            metadata_json=dict(metadata or {}),
            created_at=now,
        )
        self._session.add(row)
        await self._session.commit()
        return AuditLogRecord(
            id=row.id,
            actor_id=row.actor_id,
            actor_role=row.actor_role,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            ip_hash=row.ip_hash,
            request_id=row.request_id,
            metadata=row.metadata_json,
            created_at=row.created_at,
        )

    async def list_audit_logs(
        self,
        *,
        actor_id: str | None = None,
        limit: int = 100,
    ) -> list[AuditLogRecord]:
        stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        if actor_id is not None:
            stmt = stmt.where(AuditLog.actor_id == actor_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            AuditLogRecord(
                id=r.id,
                actor_id=r.actor_id,
                actor_role=r.actor_role,
                action=r.action,
                resource_type=r.resource_type,
                resource_id=r.resource_id,
                ip_hash=r.ip_hash,
                request_id=r.request_id,
                metadata=r.metadata_json,
                created_at=r.created_at,
            )
            for r in rows
        ]
