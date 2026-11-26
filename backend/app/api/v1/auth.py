from __future__ import annotations

from collections.abc import AsyncGenerator
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Header, Query, Request, Response, status

from app.api.v1.geography import _get_default_repository as get_geography_repository
from app.core.config import Settings, get_settings
from app.core.database import get_session_factory
from app.core.errors import AppError
from app.core.rbac import AuthenticatedActor, get_current_actor, require_roles
from app.models.identity import UserRole
from app.repositories.geography import GeographyRepository
from app.repositories.identity import IdentityRepository, InMemoryIdentityRepository
from app.repositories.identity_postgres import PostgresIdentityRepository
from app.schemas.identity import (
    AuditLogEntryDTO,
    AuthTokenResponseDTO,
    OtpRequestDTO,
    OtpRequestResponseDTO,
    OtpVerifyDTO,
    PdpaDeletionResponseDTO,
    PdpaExportDTO,
    PhiScopeCheckDTO,
    RefreshRequestDTO,
    UpdateProfileDTO,
    UpdateUserRoleDTO,
    UserProfileDTO,
)
from app.services.identity import IdentityService
from app.services.sms import SandboxSmsProvider, SmsProvider

REFRESH_COOKIE_NAME = "dw_refresh_token"

router = APIRouter()


@lru_cache(maxsize=1)
def _get_in_memory_identity_repository() -> IdentityRepository:
    return InMemoryIdentityRepository()


async def get_identity_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AsyncGenerator[IdentityRepository, None]:
    if settings.data_backend == "postgres":
        async with get_session_factory()() as session:
            yield PostgresIdentityRepository(session)
        return
    yield _get_in_memory_identity_repository()


@lru_cache(maxsize=1)
def get_sms_provider() -> SandboxSmsProvider:
    return SandboxSmsProvider()


def get_identity_service(
    identity_repo: Annotated[IdentityRepository, Depends(get_identity_repository)],
    geo_repo: Annotated[GeographyRepository, Depends(get_geography_repository)],
    sms_provider: Annotated[SmsProvider, Depends(get_sms_provider)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> IdentityService:
    return IdentityService(
        identity_repo=identity_repo,
        geography_repo=geo_repo,
        sms_provider=sms_provider,
        settings=settings,
    )


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _request_id(request: Request) -> str | None:
    value = getattr(request.state, "request_id", None)
    return str(value) if value is not None else None


def _set_refresh_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        httponly=True,
        secure=settings.is_production_like,
        samesite="lax",
        path="/api/v1/auth",
    )


@router.post(
    "/auth/otp/request",
    response_model=OtpRequestResponseDTO,
    tags=["Authentication"],
    summary="Request a 6-digit SMS OTP for Sri Lankan mobile authentication",
)
async def request_otp(
    payload: OtpRequestDTO,
    request: Request,
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> OtpRequestResponseDTO:
    return await service.request_otp(
        raw_phone=payload.phone,
        preferred_lang=payload.preferred_lang,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )


@router.post(
    "/auth/otp/verify",
    response_model=AuthTokenResponseDTO,
    tags=["Authentication"],
    summary="Verify OTP, issue short-lived JWT access token, and set HttpOnly refresh cookie",
)
async def verify_otp(
    payload: OtpVerifyDTO,
    request: Request,
    response: Response,
    service: Annotated[IdentityService, Depends(get_identity_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthTokenResponseDTO:
    auth_response, raw_refresh = await service.verify_otp(
        raw_phone=payload.phone,
        otp_code=payload.otp_code,
        preferred_lang=payload.preferred_lang,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )
    _set_refresh_cookie(response, raw_refresh, settings)
    return auth_response


@router.post(
    "/auth/refresh",
    response_model=AuthTokenResponseDTO,
    tags=["Authentication"],
    summary="Rotate refresh token and issue a new JWT access token (with reuse detection)",
)
async def refresh_session(
    request: Request,
    response: Response,
    service: Annotated[IdentityService, Depends(get_identity_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    payload: RefreshRequestDTO | None = None,
    dw_refresh_token: Annotated[str | None, Cookie(alias=REFRESH_COOKIE_NAME)] = None,
) -> AuthTokenResponseDTO:
    raw_token = dw_refresh_token or (payload.refresh_token if payload else None)
    auth_response, next_refresh = await service.refresh_session(
        raw_refresh_token=raw_token,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )
    _set_refresh_cookie(response, next_refresh, settings)
    return auth_response


@router.post(
    "/auth/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Authentication"],
    summary="Revoke refresh token family and clear authentication cookie",
)
async def logout(
    request: Request,
    response: Response,
    service: Annotated[IdentityService, Depends(get_identity_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    authorization: Annotated[str | None, Header()] = None,
    dw_refresh_token: Annotated[str | None, Cookie(alias=REFRESH_COOKIE_NAME)] = None,
) -> Response:
    actor: AuthenticatedActor | None = None
    if authorization:
        try:
            actor = get_current_actor(authorization=authorization, settings=settings)
        except AppError:
            actor = None
    await service.logout(
        raw_refresh_token=dw_refresh_token,
        actor=actor,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get(
    "/users/me",
    response_model=UserProfileDTO,
    tags=["Users & PDPA"],
    summary="Get the authenticated user's profile and RBAC scope",
)
async def get_me(
    actor: Annotated[AuthenticatedActor, Depends(get_current_actor)],
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> UserProfileDTO:
    return await service.get_profile(actor)


@router.patch(
    "/users/me",
    response_model=UserProfileDTO,
    tags=["Users & PDPA"],
    summary="Update profile preferences, home GN division, or PDPA consent version",
)
async def update_me(
    payload: UpdateProfileDTO,
    request: Request,
    actor: Annotated[AuthenticatedActor, Depends(get_current_actor)],
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> UserProfileDTO:
    return await service.update_profile(
        actor=actor,
        payload=payload,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )


@router.get(
    "/users/me/export",
    response_model=PdpaExportDTO,
    tags=["Users & PDPA"],
    summary="Download all personal data held for the authenticated user (PDPA Act No. 9 of 2022)",
)
async def export_my_data(
    request: Request,
    actor: Annotated[AuthenticatedActor, Depends(get_current_actor)],
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> PdpaExportDTO:
    return await service.export_pdpa_data(
        actor=actor,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )


@router.delete(
    "/users/me",
    response_model=PdpaDeletionResponseDTO,
    tags=["Users & PDPA"],
    summary="Erase personal PII and close account under Sri Lanka PDPA Act No. 9 of 2022",
)
async def delete_my_account(
    request: Request,
    response: Response,
    actor: Annotated[AuthenticatedActor, Depends(get_current_actor)],
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> PdpaDeletionResponseDTO:
    result = await service.delete_pdpa_account(
        actor=actor,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    return result


@router.get(
    "/phi/scope",
    response_model=PhiScopeCheckDTO,
    tags=["PHI & RBAC"],
    summary="Inspect and validate GN/MOH operational scope for PHI and MOH officials",
)
async def check_phi_scope(
    actor: Annotated[
        AuthenticatedActor,
        Depends(
            require_roles(
                UserRole.PHI,
                UserRole.MOH_ADMIN,
                UserRole.NDCU_ANALYST,
                UserRole.SYS_ADMIN,
            )
        ),
    ],
    service: Annotated[IdentityService, Depends(get_identity_service)],
    gn_code: Annotated[str | None, Query()] = None,
) -> PhiScopeCheckDTO:
    return await service.verify_phi_scope(actor=actor, gn_code=gn_code)


@router.patch(
    "/admin/users/{user_id}/role",
    response_model=UserProfileDTO,
    tags=["Admin & Audit"],
    summary="Assign user role, MOH scope, and PHI GN division assignments (sys_admin only)",
)
async def update_user_role(
    user_id: str,
    payload: UpdateUserRoleDTO,
    request: Request,
    admin_actor: Annotated[AuthenticatedActor, Depends(require_roles(UserRole.SYS_ADMIN))],
    service: Annotated[IdentityService, Depends(get_identity_service)],
) -> UserProfileDTO:
    return await service.update_user_role_and_scope(
        admin_actor=admin_actor,
        target_user_id=user_id,
        payload=payload,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )


@router.get(
    "/admin/audit-logs",
    response_model=list[AuditLogEntryDTO],
    tags=["Admin & Audit"],
    summary="Read immutable audit log entries (sys_admin and ndcu_analyst only)",
)
async def list_audit_logs(
    request: Request,
    actor: Annotated[
        AuthenticatedActor,
        Depends(require_roles(UserRole.SYS_ADMIN, UserRole.NDCU_ANALYST)),
    ],
    service: Annotated[IdentityService, Depends(get_identity_service)],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[AuditLogEntryDTO]:
    return await service.list_audit_logs(
        actor=actor,
        limit=limit,
        client_ip=_client_ip(request),
        request_id=_request_id(request),
    )
