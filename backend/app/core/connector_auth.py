"""Auth for Business Insights read-only connector routes."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.core.rate_limit import check_rate_limit
from app.core.security import verify_password
from app.models import ConnectorApiKey, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class ConnectorContext:
    organization_id: UUID
    auth_mode: str  # "env_token" | "api_key" | "user_jwt"
    key_id: UUID | None = None
    user_id: UUID | None = None
    role: str | None = None


def mint_connector_secret() -> tuple[str, str, str]:
    """Return (raw_key, prefix, hash_for_storage)."""
    from app.core.security import hash_password

    raw = f"scrm_{secrets.token_urlsafe(32)}"
    prefix = raw[:12]
    return raw, prefix, hash_password(raw)


def resolve_connector_context(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ] = None,
    db: Session = Depends(get_db),
) -> ConnectorContext:
    """
    Authenticate Insights connector calls via (in order):
    1. Env INSIGHTS_CONNECTOR_TOKEN (+ INSIGHTS_CONNECTOR_ORG_ID)
    2. Hashed connector_api_keys row
    3. User JWT with admin or sales_manager role
    """
    settings = get_settings()
    if credentials is None or not credentials.credentials:
        raise ApiError(
            status_code=401,
            code="unauthorized",
            message="Missing Bearer connector token or user JWT",
        )
    token = credentials.credentials

    # Rate-limit lightly per token fingerprint
    check_rate_limit(
        f"connector:{token[:24]}",
        limit=settings.connector_rate_limit,
        window_seconds=settings.connector_rate_window_seconds,
        message="Connector rate limit exceeded",
    )

    env_token = (settings.insights_connector_token or "").strip()
    env_org = (settings.insights_connector_org_id or "").strip()
    if env_token and secrets.compare_digest(token, env_token):
        if not env_org:
            raise ApiError(
                status_code=500,
                code="misconfigured",
                message="INSIGHTS_CONNECTOR_ORG_ID required when using env token",
            )
        try:
            org_id = UUID(env_org)
        except ValueError as exc:
            raise ApiError(
                status_code=500,
                code="misconfigured",
                message="INSIGHTS_CONNECTOR_ORG_ID must be a UUID",
            ) from exc
        return ConnectorContext(
            organization_id=org_id,
            auth_mode="env_token",
        )

    # Try hashed API keys (prefix match then verify)
    if token.startswith("scrm_"):
        prefix = token[:12]
        candidates = db.scalars(
            select(ConnectorApiKey).where(
                ConnectorApiKey.key_prefix == prefix,
                ConnectorApiKey.revoked_at.is_(None),
            )
        ).all()
        for key in candidates:
            if verify_password(token, key.key_hash):
                return ConnectorContext(
                    organization_id=key.organization_id,
                    auth_mode="api_key",
                    key_id=key.id,
                )

    # Fallback: staff JWT (manager/admin) for local demos
    try:
        auth = get_current_user(credentials=credentials, db=db)
    except ApiError:
        raise ApiError(
            status_code=401,
            code="invalid_token",
            message="Invalid connector token or user JWT",
        ) from None
    if auth.role not in {
        UserRole.ADMIN.value,
        UserRole.SALES_MANAGER.value,
    }:
        raise ApiError(
            status_code=403,
            code="forbidden",
            message="Connector access requires admin/manager JWT or connector key",
        )
    return ConnectorContext(
        organization_id=auth.organization_id,
        auth_mode="user_jwt",
        user_id=auth.user_id,
        role=auth.role,
    )


def utcnow() -> datetime:
    return datetime.now(UTC)
