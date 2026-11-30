"""Export one organization's CRM data to JSON (pilot data portability).

Usage:
  python -m scripts.export_org --org-slug acme-services --out /tmp/export.json

Never commit export files. Free/local only.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import (
    Activity,
    AuditEvent,
    Company,
    Contact,
    Deal,
    Lead,
    Organization,
    Task,
)


def _ser(value):
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value


def _row(model, columns: list[str]) -> dict:
    return {c: _ser(getattr(model, c)) for c in columns}


def export_org(org_slug: str) -> dict:
    db = SessionLocal()
    try:
        org = db.scalar(select(Organization).where(Organization.slug == org_slug))
        if org is None:
            raise SystemExit(f"Organization slug not found: {org_slug}")
        oid = org.id
        payload = {
            "exported_at": datetime.utcnow().isoformat() + "Z",
            "organization": _row(org, ["id", "name", "slug", "created_at"]),
            "companies": [
                _row(r, ["id", "name", "domain", "industry", "phone", "website", "archived"])
                for r in db.scalars(
                    select(Company).where(Company.organization_id == oid)
                ).all()
            ],
            "contacts": [
                _row(
                    r,
                    [
                        "id",
                        "company_id",
                        "owner_user_id",
                        "first_name",
                        "last_name",
                        "email",
                        "phone",
                        "title",
                        "notes",
                        "archived",
                    ],
                )
                for r in db.scalars(
                    select(Contact).where(Contact.organization_id == oid)
                ).all()
            ],
            "leads": [
                _row(
                    r,
                    [
                        "id",
                        "title",
                        "status",
                        "company_id",
                        "contact_id",
                        "source_id",
                        "owner_user_id",
                        "notes",
                        "archived",
                    ],
                )
                for r in db.scalars(select(Lead).where(Lead.organization_id == oid)).all()
            ],
            "deals": [
                _row(
                    r,
                    [
                        "id",
                        "name",
                        "pipeline_id",
                        "stage_id",
                        "company_id",
                        "contact_id",
                        "owner_user_id",
                        "amount",
                        "currency",
                        "probability",
                        "expected_close_date",
                        "won_reason",
                        "lost_reason",
                        "archived",
                    ],
                )
                for r in db.scalars(select(Deal).where(Deal.organization_id == oid)).all()
            ],
            "activities": [
                _row(
                    r,
                    [
                        "id",
                        "activity_type",
                        "subject",
                        "body",
                        "occurred_at",
                        "lead_id",
                        "deal_id",
                        "contact_id",
                        "company_id",
                        "actor_user_id",
                    ],
                )
                for r in db.scalars(
                    select(Activity).where(Activity.organization_id == oid)
                ).all()
            ],
            "tasks": [
                _row(
                    r,
                    [
                        "id",
                        "title",
                        "description",
                        "due_at",
                        "priority",
                        "status",
                        "assignee_user_id",
                        "lead_id",
                        "deal_id",
                        "contact_id",
                        "completed_at",
                    ],
                )
                for r in db.scalars(select(Task).where(Task.organization_id == oid)).all()
            ],
            "audit_events": [
                _row(
                    r,
                    [
                        "id",
                        "actor_user_id",
                        "entity_type",
                        "entity_id",
                        "action",
                        "summary",
                        "details_json",
                        "created_at",
                    ],
                )
                for r in db.scalars(
                    select(AuditEvent).where(AuditEvent.organization_id == oid)
                ).all()
            ],
        }
        return payload
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Export one org to JSON")
    parser.add_argument("--org-slug", required=True)
    parser.add_argument("--out", required=True, help="Output JSON path")
    args = parser.parse_args()
    data = export_org(args.org_slug)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
