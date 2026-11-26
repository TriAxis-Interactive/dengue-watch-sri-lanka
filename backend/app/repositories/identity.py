from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

from app.models.identity import UserRole


@dataclass(slots=True)
class UserRecord:
    id: str
    phone_blind_index: str | None
    phone_ciphertext: str | None
    display_name: str | None
    role: UserRole
    preferred_lang: str
    home_gn_code: str | None
    assigned_moh_code: str | None
    trust_score: float
    is_suspended: bool
    consent_version: str | None
    consent_at: datetime | None
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class OtpChallengeRecord:
    id: str
    phone_blind_index: str
    code_hash: str
    salt: str
    attempts: int
    expires_at: datetime
    consumed_at: datetime | None
    created_at: datetime


@dataclass(slots=True)
class RefreshTokenRecord:
    id: str
    user_id: str
    family_id: str
    token_hash: str
    expires_at: datetime
    revoked_at: datetime | None
    replaced_by_id: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class PhiAssignmentRecord:
    user_id: str
    gn_code: str
    moh_code: str
    is_primary: bool = True


@dataclass(frozen=True, slots=True)
class AuditLogRecord:
    id: str
    actor_id: str | None
    actor_role: str
    action: str
    resource_type: str
    resource_id: str | None
    ip_hash: str | None
    request_id: str | None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class IdentityRepository(Protocol):
    async def count_recent_otp_requests(
        self, phone_blind_index: str, *, since: datetime
    ) -> int: ...

    async def create_otp_challenge(
        self,
        *,
        phone_blind_index: str,
        code_hash: str,
        salt: str,
        expires_at: datetime,
    ) -> OtpChallengeRecord: ...

    async def get_latest_active_otp(
        self, phone_blind_index: str
    ) -> OtpChallengeRecord | None: ...

    async def increment_otp_attempts(self, otp_id: str) -> int: ...

    async def consume_otp(self, otp_id: str, *, consumed_at: datetime) -> None: ...

    async def get_user_by_id(self, user_id: str) -> UserRecord | None: ...

    async def get_user_by_phone_index(self, phone_blind_index: str) -> UserRecord | None: ...

    async def create_user(
        self,
        *,
        phone_blind_index: str,
        phone_ciphertext: str,
        preferred_lang: str,
        role: UserRole = UserRole.CITIZEN,
    ) -> UserRecord: ...

    async def save_user(self, user: UserRecord) -> UserRecord: ...

    async def get_phi_assignments(self, user_id: str) -> list[PhiAssignmentRecord]: ...

    async def replace_phi_assignments(
        self, user_id: str, assignments: list[PhiAssignmentRecord]
    ) -> list[PhiAssignmentRecord]: ...

    async def create_refresh_token(
        self,
        *,
        user_id: str,
        family_id: str,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshTokenRecord: ...

    async def get_refresh_token_by_hash(self, token_hash: str) -> RefreshTokenRecord | None: ...

    async def mark_refresh_token_rotated(
        self, token_id: str, *, replaced_by_id: str, revoked_at: datetime
    ) -> None: ...

    async def revoke_token_family(self, family_id: str, *, revoked_at: datetime) -> None: ...

    async def revoke_all_user_tokens(self, user_id: str, *, revoked_at: datetime) -> None: ...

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
    ) -> AuditLogRecord: ...

    async def list_audit_logs(
        self,
        *,
        actor_id: str | None = None,
        limit: int = 100,
    ) -> list[AuditLogRecord]: ...


class InMemoryIdentityRepository:
    """In-memory repository for deterministic security tests and zero-Docker local dev."""

    def __init__(self) -> None:
        self._users: dict[str, UserRecord] = {}
        self._otp_challenges: list[OtpChallengeRecord] = []
        self._refresh_tokens: dict[str, RefreshTokenRecord] = {}
        self._phi_assignments: dict[str, list[PhiAssignmentRecord]] = {}
        self._audit_logs: list[AuditLogRecord] = []

    async def count_recent_otp_requests(
        self, phone_blind_index: str, *, since: datetime
    ) -> int:
        return sum(
            1
            for item in self._otp_challenges
            if item.phone_blind_index == phone_blind_index and item.created_at >= since
        )

    async def create_otp_challenge(
        self,
        *,
        phone_blind_index: str,
        code_hash: str,
        salt: str,
        expires_at: datetime,
    ) -> OtpChallengeRecord:
        record = OtpChallengeRecord(
            id=str(uuid.uuid4()),
            phone_blind_index=phone_blind_index,
            code_hash=code_hash,
            salt=salt,
            attempts=0,
            expires_at=expires_at,
            consumed_at=None,
            created_at=datetime.now(UTC),
        )
        self._otp_challenges.append(record)
        return record

    async def get_latest_active_otp(
        self, phone_blind_index: str
    ) -> OtpChallengeRecord | None:
        matching = [
            item
            for item in self._otp_challenges
            if item.phone_blind_index == phone_blind_index and item.consumed_at is None
        ]
        if not matching:
            return None
        return max(matching, key=lambda item: item.created_at)

    async def increment_otp_attempts(self, otp_id: str) -> int:
        for item in self._otp_challenges:
            if item.id == otp_id:
                item.attempts += 1
                return item.attempts
        return 0

    async def consume_otp(self, otp_id: str, *, consumed_at: datetime) -> None:
        for item in self._otp_challenges:
            if item.id == otp_id:
                item.consumed_at = consumed_at
                return

    async def get_user_by_id(self, user_id: str) -> UserRecord | None:
        return self._users.get(user_id)

    async def get_user_by_phone_index(self, phone_blind_index: str) -> UserRecord | None:
        for user in self._users.values():
            if user.phone_blind_index == phone_blind_index:
                return user
        return None

    async def create_user(
        self,
        *,
        phone_blind_index: str,
        phone_ciphertext: str,
        preferred_lang: str,
        role: UserRole = UserRole.CITIZEN,
    ) -> UserRecord:
        now = datetime.now(UTC)
        user = UserRecord(
            id=str(uuid.uuid4()),
            phone_blind_index=phone_blind_index,
            phone_ciphertext=phone_ciphertext,
            display_name=None,
            role=role,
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
        self._users[user.id] = user
        return user

    async def save_user(self, user: UserRecord) -> UserRecord:
        user.updated_at = datetime.now(UTC)
        self._users[user.id] = user
        return user

    async def get_phi_assignments(self, user_id: str) -> list[PhiAssignmentRecord]:
        return list(self._phi_assignments.get(user_id, []))

    async def replace_phi_assignments(
        self, user_id: str, assignments: list[PhiAssignmentRecord]
    ) -> list[PhiAssignmentRecord]:
        self._phi_assignments[user_id] = list(assignments)
        return list(assignments)

    async def create_refresh_token(
        self,
        *,
        user_id: str,
        family_id: str,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshTokenRecord:
        record = RefreshTokenRecord(
            id=str(uuid.uuid4()),
            user_id=user_id,
            family_id=family_id,
            token_hash=token_hash,
            expires_at=expires_at,
            revoked_at=None,
            replaced_by_id=None,
            created_at=datetime.now(UTC),
        )
        self._refresh_tokens[token_hash] = record
        return record

    async def get_refresh_token_by_hash(self, token_hash: str) -> RefreshTokenRecord | None:
        return self._refresh_tokens.get(token_hash)

    async def mark_refresh_token_rotated(
        self, token_id: str, *, replaced_by_id: str, revoked_at: datetime
    ) -> None:
        for record in self._refresh_tokens.values():
            if record.id == token_id:
                record.revoked_at = revoked_at
                record.replaced_by_id = replaced_by_id
                return

    async def revoke_token_family(self, family_id: str, *, revoked_at: datetime) -> None:
        for record in self._refresh_tokens.values():
            if record.family_id == family_id and record.revoked_at is None:
                record.revoked_at = revoked_at

    async def revoke_all_user_tokens(self, user_id: str, *, revoked_at: datetime) -> None:
        for record in self._refresh_tokens.values():
            if record.user_id == user_id and record.revoked_at is None:
                record.revoked_at = revoked_at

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
        record = AuditLogRecord(
            id=str(uuid.uuid4()),
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_hash=ip_hash,
            request_id=request_id,
            metadata=dict(metadata or {}),
            created_at=datetime.now(UTC),
        )
        self._audit_logs.append(record)
        return record

    async def list_audit_logs(
        self,
        *,
        actor_id: str | None = None,
        limit: int = 100,
    ) -> list[AuditLogRecord]:
        items = self._audit_logs
        if actor_id is not None:
            items = [entry for entry in items if entry.actor_id == actor_id]
        return list(reversed(items))[:limit]
