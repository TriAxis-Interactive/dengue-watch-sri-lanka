from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.identity import UserRole
from app.schemas.geography import SupportedLocale

CURRENT_CONSENT_VERSION = "2026.1-pdpa"


class OtpRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phone: str = Field(..., min_length=9, max_length=20)
    preferred_lang: SupportedLocale = "en"


class OtpRequestResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["sent"] = "sent"
    expires_in_seconds: int
    masked_phone: str
    # Populated ONLY in APP_ENV=development + sandbox SMS mode for local browser testing
    dev_sandbox_otp: str | None = None


class OtpVerifyDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phone: str = Field(..., min_length=9, max_length=20)
    otp_code: str = Field(..., pattern=r"^\d{6}$")
    preferred_lang: SupportedLocale = "en"


class RefreshRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str | None = None


class PhiAssignmentDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gn_code: str
    moh_code: str
    is_primary: bool = True


class UserProfileDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    masked_phone: str | None
    display_name: str | None
    role: UserRole
    preferred_lang: SupportedLocale
    home_gn_code: str | None
    assigned_moh_code: str | None
    assigned_gn_codes: list[str]
    trust_score: float
    consent_version: str | None
    consent_at: datetime | None
    created_at: datetime


class AuthTokenResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int
    user: UserProfileDTO


class UpdateProfileDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    preferred_lang: SupportedLocale | None = None
    home_gn_code: str | None = Field(default=None, max_length=32)
    accept_consent_version: str | None = Field(default=None, max_length=32)


class AuditLogEntryDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    actor_id: str | None
    actor_role: str
    action: str
    resource_type: str
    resource_id: str | None
    request_id: str | None
    metadata: dict[str, Any]
    created_at: datetime


class PdpaExportDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exported_at: datetime
    act_reference: str = "Sri Lanka Personal Data Protection Act, No. 9 of 2022"
    phone_e164: str | None
    profile: UserProfileDTO
    phi_assignments: list[PhiAssignmentDTO]
    audit_events: list[AuditLogEntryDTO]


class PdpaDeletionResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["deleted"] = "deleted"
    user_id: str
    deleted_at: datetime
    note: str


class UpdateUserRoleDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: UserRole
    assigned_moh_code: str | None = Field(default=None, max_length=32)
    assigned_gn_codes: list[str] = Field(default_factory=list)
    is_suspended: bool | None = None


class PhiScopeCheckDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actor_id: str
    role: UserRole
    assigned_moh_code: str | None
    assigned_gn_codes: list[str]
    verified_gn_code: str | None = None
