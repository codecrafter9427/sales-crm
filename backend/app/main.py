"""Sales CRM FastAPI application entrypoint."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.errors import ApiError, error_body
from app.schemas.common import HealthResponse

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0-m1",
    description=(
        "Sales CRM portfolio MVP — Milestone 1: "
        "env/db/migrations/auth/seed/health. Full CRM workflows Coming Soon."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=error_body(
            code="validation_error",
            message="Request validation failed",
            details=exc.errors(),
        ),
    )


@app.exception_handler(ApiError)
async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    # ApiError.detail is already {error:{code,message,details}}
    body = exc.detail if isinstance(exc.detail, dict) else error_body(
        code="error",
        message=str(exc.detail),
    )
    return JSONResponse(status_code=exc.status_code, content=body)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="sales-crm",
        version="0.1.0-m1",
    )


app.include_router(api_router, prefix=settings.api_prefix)
