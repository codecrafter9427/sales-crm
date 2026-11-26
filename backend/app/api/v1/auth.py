"""Demo login placeholder — not production auth."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.errors import ApiError
from app.schemas.auth import DemoLoginRequest, DemoLoginResponse

router = APIRouter()


@router.post("/demo-login", response_model=DemoLoginResponse)
def demo_login(body: DemoLoginRequest) -> DemoLoginResponse:
    settings = get_settings()
    if (
        body.email.lower() != settings.demo_user_email.lower()
        or body.password != settings.demo_user_password
    ):
        raise ApiError(
            status_code=401,
            code="invalid_credentials",
            message="Invalid demo credentials",
        )

    return DemoLoginResponse(
        access_token="demo-token-not-for-production",
        email=settings.demo_user_email,
        role="sales_rep",
        message="Demo login placeholder. Real JWT/session auth is Coming Soon.",
    )
