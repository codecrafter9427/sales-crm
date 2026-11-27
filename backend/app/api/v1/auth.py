"""Demo login against seeded users — JWT with org claim (not production auth)."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.core.rate_limit import check_rate_limit
from app.core.security import create_access_token, verify_password
from app.models import User
from app.schemas.auth import (
    DemoLoginRequest,
    DemoLoginResponse,
    MeResponse,
    RefreshResponse,
)

router = APIRouter()


def _client_key(request: Request, email: str) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() if forwarded else (
        request.client.host if request.client else "unknown"
    )
    return f"login:{ip}:{email.lower()}"


def _expires_in_seconds() -> int:
    return get_settings().access_token_expire_minutes * 60


def _enforce_password_policy(password: str) -> None:
    settings = get_settings()
    if len(password) >= settings.password_min_length:
        return
    # Demo password exempt when demo login is enabled (seeded password is short).
    if settings.allow_demo_login and password == settings.demo_user_password:
        return
    raise ApiError(
        status_code=422,
        code="password_too_short",
        message=(
            f"Password must be at least {settings.password_min_length} characters "
            "(demo seed password exempt when ALLOW_DEMO_LOGIN=true)"
        ),
        details={"min_length": settings.password_min_length},
    )


@router.post("/demo-login", response_model=DemoLoginResponse)
def demo_login(
    body: DemoLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> DemoLoginResponse:
    settings = get_settings()
    if not settings.allow_demo_login:
        raise ApiError(
            status_code=403,
            code="demo_login_disabled",
            message="Demo login is disabled in this environment",
        )

    email = body.email.lower().strip()
    check_rate_limit(
        _client_key(request, email),
        limit=settings.login_rate_limit,
        window_seconds=settings.login_rate_window_seconds,
        message="Too many login attempts; try again later",
    )
    _enforce_password_policy(body.password)

    user = db.scalar(
        select(User)
        .options(joinedload(User.organization))
        .where(func.lower(User.email) == email, User.is_active.is_(True))
    )
    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(
            status_code=401,
            code="invalid_credentials",
            message="Invalid demo credentials",
        )

    token = create_access_token(
        user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
    )
    return DemoLoginResponse(
        access_token=token,
        expires_in=_expires_in_seconds(),
        email=user.email,
        role=user.role,
        user_id=user.id,
        organization_id=user.organization_id,
        organization_name=user.organization.name,
        full_name=user.full_name,
        message=(
            "Demo JWT issued. Prototype security only — not production-ready."
        ),
    )


@router.post("/refresh", response_model=RefreshResponse)
def refresh_access_token(
    auth: AuthContext = Depends(get_current_user),
) -> RefreshResponse:
    """Issue a fresh access token from a still-valid (non-expired) access JWT."""
    token = create_access_token(
        user_id=auth.user_id,
        organization_id=auth.organization_id,
        email=auth.email,
        role=auth.role,
    )
    return RefreshResponse(
        access_token=token,
        expires_in=_expires_in_seconds(),
    )


@router.get("/me", response_model=MeResponse)
def me(auth: AuthContext = Depends(get_current_user)) -> MeResponse:
    return MeResponse(
        user_id=auth.user_id,
        email=auth.email,
        full_name=auth.user.full_name,
        role=auth.role,
        organization_id=auth.organization_id,
        organization_name=auth.user.organization.name
        if auth.user.organization
        else "",
    )
