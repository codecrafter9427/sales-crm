"""Helpers for Coming Soon CRM routes."""

from fastapi.responses import JSONResponse

from app.core.errors import coming_soon


def stub(feature: str) -> JSONResponse:
    return coming_soon(feature)
