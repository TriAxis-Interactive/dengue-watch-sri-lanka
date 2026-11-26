from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(StrEnum):
    PUBLIC = "public"
    CITIZEN = "citizen"
    VOLUNTEER = "volunteer"
    MODERATOR = "moderator"
    PHI = "phi"
    MOH_ADMIN = "moh_admin"
    NDCU_ANALYST = "ndcu_analyst"
    SYS_ADMIN = "sys_admin"


class User(Base):
    """Minimal-PII user account compliant with Sri Lanka PDPA (Act No. 9 of 2022). No NIC stored."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "trust_score >= 0.0 AND trust_score <= 1.0",
            name="ck_users_trust_score_range",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    # Keyed HMAC-SHA256 blind index of E.164 phone; cleared to NULL upon PDPA account deletion
    phone_blind_index: Mapped[str | None] = mapped_column(
        String(64), unique=True, nullable=True, index=True
    )
    # AES-256-GCM encrypted E.164 phone (base64 nonce||ciphertext||tag); cleared upon PDPA deletion
    phone_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    role: Mapped[str] = mapped_column(
        String(32), nullable=False, default=UserRole.CITIZEN.value, index=True
    )
    preferred_lang: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    home_gn_code: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("gn_divisions.code", ondelete="SET NULL"), nullable=True
    )
    assigned_moh_code: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("moh_areas.code", ondelete="SET NULL"), nullable=True, index=True
    )
    trust_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    is_suspended: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    phi_assignments: Mapped[list[PhiAssignment]] = relationship(back_populates="user")


class OtpCode(Base):
    """Short-lived hashed OTP challenge (5-min TTL, max 3 attempts)."""

    __tablename__ = "otp_codes"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="ck_otp_codes_attempts_non_negative"),
        Index("ix_otp_codes_phone_created", "phone_blind_index", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    phone_blind_index: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    salt: Mapped[str] = mapped_column(String(64), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RefreshToken(Base):
    """Rotating refresh token family supporting replay/reuse revocation."""

    __tablename__ = "refresh_tokens"
    __table_args__ = (Index("ix_refresh_tokens_user_family", "user_id", "family_id"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    family_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class PhiAssignment(Base):
    """Maps a PHI user strictly to the GN divisions they are authorized to inspect."""

    __tablename__ = "phi_assignments"
    __table_args__ = (
        UniqueConstraint("user_id", "gn_code", name="uq_phi_assignments_user_gn"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    gn_code: Mapped[str] = mapped_column(
        String(32), ForeignKey("gn_divisions.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    moh_code: Mapped[str] = mapped_column(
        String(32), ForeignKey("moh_areas.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped[User] = relationship(back_populates="phi_assignments")


class AuditLog(Base):
    """Immutable append-only audit trail for personal data, auth, RBAC, and report actions."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_actor_created", "actor_id", "created_at"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
