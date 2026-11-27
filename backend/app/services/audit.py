"""Thin helper to append AuditEvent rows."""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import AuditEvent


def write_audit(
    db: Session,
    *,
    organization_id: UUID,
    actor_user_id: UUID | None,
    entity_type: str,
    entity_id: UUID | None,
    action: str,
    summary: str,
    details: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        summary=summary,
        details_json=json.dumps(details) if details is not None else None,
    )
    db.add(event)
    return event
