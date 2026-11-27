"""Admin mint/list/revoke of Insights connector API keys."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.connector_auth import mint_connector_secret
from app.core.db import get_db
from app.core.deps import AuthContext, require_roles
from app.core.errors import ApiError
from app.models import ConnectorApiKey, UserRole
from app.schemas.connectors import (
    ConnectorKeyCreateRequest,
    ConnectorKeyCreatedResponse,
    ConnectorKeyListResponse,
    ConnectorKeyOut,
)
from app.services.audit import write_audit

router = APIRouter()


@router.get("", response_model=ConnectorKeyListResponse)
def list_connector_keys(
    auth: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ConnectorKeyListResponse:
    rows = db.scalars(
        select(ConnectorApiKey)
        .where(ConnectorApiKey.organization_id == auth.organization_id)
        .order_by(ConnectorApiKey.created_at.desc())
    ).all()
    return ConnectorKeyListResponse(
        items=[ConnectorKeyOut.model_validate(r) for r in rows],
        organization_id=auth.organization_id,
    )


@router.post("", response_model=ConnectorKeyCreatedResponse, status_code=201)
def create_connector_key(
    body: ConnectorKeyCreateRequest,
    auth: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ConnectorKeyCreatedResponse:
    scopes = (body.scopes or "insights:read").strip() or "insights:read"
    if "insights:read" not in scopes:
        raise ApiError(
            status_code=422,
            code="validation_error",
            message="scopes must include insights:read",
        )
    raw, prefix, key_hash = mint_connector_secret()
    row = ConnectorApiKey(
        organization_id=auth.organization_id,
        name=body.name.strip(),
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=scopes,
        created_by_user_id=auth.user_id,
    )
    db.add(row)
    db.flush()
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="connector_api_key",
        entity_id=row.id,
        action="create",
        summary=f"Created connector API key '{row.name}'",
        details={"key_prefix": prefix, "scopes": scopes},
    )
    db.commit()
    db.refresh(row)
    return ConnectorKeyCreatedResponse(
        id=row.id,
        organization_id=row.organization_id,
        name=row.name,
        key_prefix=row.key_prefix,
        scopes=row.scopes,
        revoked_at=row.revoked_at,
        created_at=row.created_at,
        api_key=raw,
    )


@router.post("/{key_id}/revoke", response_model=ConnectorKeyOut)
def revoke_connector_key(
    key_id: UUID,
    auth: AuthContext = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ConnectorKeyOut:
    row = db.get(ConnectorApiKey, key_id)
    if row is None or row.organization_id != auth.organization_id:
        raise ApiError(
            status_code=404, code="not_found", message="Connector key not found"
        )
    if row.revoked_at is None:
        row.revoked_at = datetime.now(UTC)
        write_audit(
            db,
            organization_id=auth.organization_id,
            actor_user_id=auth.user_id,
            entity_type="connector_api_key",
            entity_id=row.id,
            action="revoke",
            summary=f"Revoked connector API key '{row.name}'",
            details={"key_prefix": row.key_prefix},
        )
        db.commit()
        db.refresh(row)
    return ConnectorKeyOut.model_validate(row)
