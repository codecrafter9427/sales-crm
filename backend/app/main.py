"""Sales CRM FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.core.errors import ApiError, error_body
from app.core.logging_middleware import CorrelationIdMiddleware, configure_logging
from app.core.version import APP_VERSION, SERVICE_NAME
from app.schemas.common import HealthResponse, ReadyResponse

settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.assert_production_safe()
    yield


app = FastAPI(
    title=settings.app_name,
    version=APP_VERSION,
    description=(
        "Sales CRM portfolio MVP — Milestone 7: "
        "production readiness (authz, audit history, ops hardening)."
    ),
    lifespan=lifespan,
)

# Correlation middleware outermost so every response gets X-Request-ID.
app.add_middleware(CorrelationIdMiddleware)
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
        service=SERVICE_NAME,
        version=APP_VERSION,
    )


@app.get("/health/ready", response_model=ReadyResponse, tags=["health"])
def health_ready() -> ReadyResponse:
    """Optional readiness probe — pings the database."""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:
        raise ApiError(
            status_code=503,
            code="unavailable",
            message="Database not ready",
            details={"database": "error"},
        ) from exc
    return ReadyResponse(
        status="ok",
        service=SERVICE_NAME,
        version=APP_VERSION,
        database="ok",
    )


app.include_router(api_router, prefix=settings.api_prefix)
