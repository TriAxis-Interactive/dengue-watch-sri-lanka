from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Annotated, Any

import jwt
from fastapi import Depends, Header, status

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.models.identity import UserRole


@dataclass(frozen=True, slots=True)
class AuthenticatedActor:
    user_id: str
    role: UserRole
    assigned_gn_codes: frozenset[str]
    assigned_moh_code: str | None


def get_current_actor(
    authorization: Annotated[str | None, Header()] = None,
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> AuthenticatedActor:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            title="Authentication Required",
            detail="A valid Bearer access token is required.",
            error_type="https://denguewatch.lk/errors/unauthorized",
        )

    raw_token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(raw_token, settings=settings)
        role = UserRole(str(payload["role"]))
        gns = frozenset(str(code) for code in payload.get("gns", []))
        moh_val = payload.get("moh")
        return AuthenticatedActor(
            user_id=str(payload["sub"]),
            role=role,
            assigned_gn_codes=gns,
            assigned_moh_code=str(moh_val) if moh_val is not None else None,
        )
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            title="Invalid Access Token",
            detail="Your session token is invalid or expired. Please sign in again.",
            error_type="https://denguewatch.lk/errors/invalid-token",
        ) from exc


def require_roles(
    *allowed_roles: UserRole,
) -> Callable[[AuthenticatedActor], Coroutine[Any, Any, AuthenticatedActor]]:
    allowed = frozenset(allowed_roles)

    async def _guard(
        actor: Annotated[AuthenticatedActor, Depends(get_current_actor)],
    ) -> AuthenticatedActor:
        if actor.role not in allowed:
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                title="Insufficient Permissions",
                detail="Your role does not permit access to this resource.",
                error_type="https://denguewatch.lk/errors/forbidden",
            )
        return actor

    return _guard


def assert_gn_access(
    actor: AuthenticatedActor,
    *,
    gn_code: str,
    moh_code: str | None = None,
) -> None:
    """Enforce row-level GN/MOH scope isolation (prevents cross-GN IDOR for PHIs)."""
    normalized_gn = gn_code.upper()
    if actor.role in {UserRole.SYS_ADMIN, UserRole.NDCU_ANALYST}:
        return
    if actor.role == UserRole.PHI:
        if normalized_gn in {code.upper() for code in actor.assigned_gn_codes}:
            return
    elif (
        actor.role == UserRole.MOH_ADMIN
        and moh_code is not None
        and actor.assigned_moh_code is not None
        and actor.assigned_moh_code.upper() == moh_code.upper()
    ):
        return

    raise AppError(
        status_code=status.HTTP_403_FORBIDDEN,
        title="Area Scope Forbidden",
        detail="You are not authorized to access records outside your assigned GN/MOH area.",
        error_type="https://denguewatch.lk/errors/area-scope-forbidden",
    )


def assert_moh_access(actor: AuthenticatedActor, *, moh_code: str) -> None:
    normalized_moh = moh_code.upper()
    if actor.role in {UserRole.SYS_ADMIN, UserRole.NDCU_ANALYST}:
        return
    if (
        actor.role == UserRole.MOH_ADMIN
        and actor.assigned_moh_code is not None
        and actor.assigned_moh_code.upper() == normalized_moh
    ):
        return
    raise AppError(
        status_code=status.HTTP_403_FORBIDDEN,
        title="MOH Scope Forbidden",
        detail="You are not authorized to access records outside your assigned MOH area.",
        error_type="https://denguewatch.lk/errors/moh-scope-forbidden",
    )
