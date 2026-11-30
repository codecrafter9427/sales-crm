"""FastAPI dependencies — auth and organization scoping."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.db import get_db
from app.core.errors import ApiError
from app.core.security import decode_access_token
from app.models import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    user_id: UUID
    organization_id: UUID
    email: str
    role: str
    user: User


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ] = None,
    db: Session = Depends(get_db),
) -> AuthContext:
    if credentials is None or not credentials.credentials:
        raise ApiError(
            status_code=401,
            code="unauthorized",
            message="Missing Bearer token",
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise ApiError(
            status_code=401,
            code="token_expired",
            message="Access token expired",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise ApiError(
            status_code=401,
            code="invalid_token",
            message="Invalid access token",
        ) from exc

    try:
        user_id = UUID(str(payload["sub"]))
        organization_id = UUID(str(payload["org_id"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise ApiError(
            status_code=401,
            code="invalid_token",
            message="Token payload is incomplete",
        ) from exc

    user = db.scalar(
        select(User)
        .options(joinedload(User.organization))
        .where(User.id == user_id)
    )
    if user is None or not user.is_active:
        raise ApiError(
            status_code=401,
            code="unauthorized",
            message="User not found or inactive",
        )
    if user.organization_id != organization_id:
        raise ApiError(
            status_code=403,
            code="tenant_mismatch",
            message="Token organization does not match user",
        )

    return AuthContext(
        user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
        user=user,
    )


def require_roles(*roles: UserRole | str):
    allowed = {r.value if isinstance(r, UserRole) else r for r in roles}

    def _checker(auth: AuthContext = Depends(get_current_user)) -> AuthContext:
        if auth.role not in allowed:
            raise ApiError(
                status_code=403,
                code="forbidden",
                message="Insufficient role for this action",
                details={"required_roles": sorted(allowed), "role": auth.role},
            )
        return auth

    return _checker


def assert_same_org(record_org_id: UUID, auth: AuthContext) -> None:
    """Enforce that a loaded record belongs to the caller's organization."""
    if record_org_id != auth.organization_id:
        raise ApiError(
            status_code=404,
            code="not_found",
            message="Resource not found",
        )


def assert_owner_access(
    owner_user_id: UUID | None,
    auth: AuthContext,
    *,
    message: str = "Resource not found",
) -> None:
    """Sales Reps may only access records they own (404 to avoid existence leaks)."""
    if auth.role == UserRole.SALES_REP.value and owner_user_id != auth.user_id:
        raise ApiError(
            status_code=404,
            code="not_found",
            message=message,
        )
