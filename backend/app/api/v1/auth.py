"""Demo login against seeded users — JWT with org claim (not production auth)."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.core.security import create_access_token, verify_password
from app.models import User
from app.schemas.auth import DemoLoginRequest, DemoLoginResponse, MeResponse

router = APIRouter()


@router.post("/demo-login", response_model=DemoLoginResponse)
def demo_login(
    body: DemoLoginRequest,
    db: Session = Depends(get_db),
) -> DemoLoginResponse:
    email = body.email.lower().strip()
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
