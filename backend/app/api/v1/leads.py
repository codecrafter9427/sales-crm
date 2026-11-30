"""Leads — org-scoped CRUD with list filters and CSV import/export."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import (
    ensure_optional_company,
    ensure_optional_contact,
    ensure_optional_user,
)
from app.core.db import get_db
from app.core.deps import (
    AuthContext,
    assert_owner_access,
    assert_same_org,
    get_current_user,
)
from app.core.errors import ApiError
from app.models import Lead, LeadSource, LeadStatus, UserRole
from app.schemas.duplicates import CsvImportResult
from app.schemas.leads import (
    LeadCreateRequest,
    LeadListResponse,
    LeadOut,
    LeadUpdateRequest,
)
from app.services.audit import write_audit
from app.services.csv_io import (
    CSV_MAX_BYTES,
    LEAD_EXPORT_FIELDS,
    parse_csv,
    rows_to_csv,
)

router = APIRouter()

VALID_STATUSES = {s.value for s in LeadStatus}
_AUDIT_LEAD_FIELDS = (
    "title",
    "status",
    "owner_user_id",
    "source_id",
    "company_id",
    "contact_id",
    "notes",
)


@router.get("", response_model=LeadListResponse)
def list_leads(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    status: str | None = Query(None),
    owner_user_id: UUID | None = Query(None),
    source_id: UUID | None = Query(None),
    company_id: UUID | None = Query(None),
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadListResponse:
    filters = [Lead.organization_id == auth.organization_id]
    if not include_archived:
        filters.append(Lead.archived.is_(False))
    if status:
        filters.append(Lead.status == status)
    if owner_user_id:
        filters.append(Lead.owner_user_id == owner_user_id)
    if source_id:
        filters.append(Lead.source_id == source_id)
    if company_id:
        filters.append(Lead.company_id == company_id)
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Lead.owner_user_id == auth.user_id)
    if search:
        term = f"%{search.strip()}%"
        filters.append(or_(Lead.title.ilike(term), Lead.notes.ilike(term)))

    total = db.scalar(select(func.count()).select_from(Lead).where(*filters)) or 0
    rows = db.scalars(
        select(Lead)
        .where(*filters)
        .order_by(Lead.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return LeadListResponse(
        items=[LeadOut.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )


@router.get("/export")
def export_leads_csv(
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    filters = [Lead.organization_id == auth.organization_id]
    if not include_archived:
        filters.append(Lead.archived.is_(False))
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Lead.owner_user_id == auth.user_id)

    rows = db.scalars(
        select(Lead).where(*filters).order_by(Lead.updated_at.desc())
    ).all()
    payload = rows_to_csv(
        LEAD_EXPORT_FIELDS,
        [
            {
                "id": str(lead.id),
                "title": lead.title,
                "status": lead.status,
                "notes": lead.notes,
                "company_id": str(lead.company_id) if lead.company_id else "",
                "contact_id": str(lead.contact_id) if lead.contact_id else "",
                "source_id": str(lead.source_id) if lead.source_id else "",
                "owner_user_id": str(lead.owner_user_id) if lead.owner_user_id else "",
                "archived": str(lead.archived).lower(),
            }
            for lead in rows
        ],
    )
    return Response(
        content=payload,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="leads.csv"'},
    )


@router.post("/import", response_model=CsvImportResult)
async def import_leads_csv(
    file: UploadFile = File(...),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CsvImportResult:
    content_type = (file.content_type or "").lower()
    if content_type and content_type not in {
        "text/csv",
        "application/csv",
        "application/vnd.ms-excel",
        "application/octet-stream",
        "text/plain",
    }:
        raise ApiError(
            status_code=400,
            code="invalid_content_type",
            message="CSV uploads must use a CSV content type",
            details={"content_type": file.content_type},
        )
    raw = await file.read(CSV_MAX_BYTES + 1)
    if not raw:
        raise ApiError(status_code=400, code="empty_file", message="CSV file is empty")
    if len(raw) > CSV_MAX_BYTES:
        raise ApiError(
            status_code=400,
            code="file_too_large",
            message=f"CSV file exceeds {CSV_MAX_BYTES} byte limit",
            details={"max_bytes": CSV_MAX_BYTES},
        )
    try:
        parsed = parse_csv(raw)
    except Exception as exc:  # noqa: BLE001
        raise ApiError(
            status_code=400,
            code="invalid_csv",
            message=f"Could not parse CSV: {exc}",
        ) from exc

    created = 0
    skipped = 0
    errors: list[str] = []
    created_ids: list[UUID] = []

    for idx, row in enumerate(parsed, start=2):
        title = row.get("title", "").strip()
        if not title:
            skipped += 1
            errors.append(f"Row {idx}: title is required")
            continue
        status = (row.get("status") or LeadStatus.NEW.value).strip().lower()
        if status not in VALID_STATUSES:
            skipped += 1
            errors.append(f"Row {idx}: invalid status '{status}'")
            continue
        lead = Lead(
            organization_id=auth.organization_id,
            title=title[:200],
            status=status,
            notes=(row.get("notes") or None) or None,
            owner_user_id=auth.user_id,
        )
        db.add(lead)
        db.flush()
        created_ids.append(lead.id)
        created += 1

    db.commit()
    return CsvImportResult(
        created=created,
        skipped=skipped,
        errors=errors[:50],
        created_ids=created_ids,
    )


@router.get("/{lead_id}", response_model=LeadOut)
def get_lead(
    lead_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise ApiError(status_code=404, code="not_found", message="Lead not found")
    assert_same_org(lead.organization_id, auth)
    if auth.role == UserRole.SALES_REP.value and lead.owner_user_id != auth.user_id:
        raise ApiError(status_code=404, code="not_found", message="Lead not found")
    return LeadOut.model_validate(lead)


@router.post("", response_model=LeadOut, status_code=201)
def create_lead(
    body: LeadCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    status = (body.status or LeadStatus.NEW.value).lower()
    if status not in VALID_STATUSES:
        raise ApiError(
            status_code=400,
            code="invalid_status",
            message=f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}",
        )
    ensure_optional_company(db, body.company_id, auth)
    ensure_optional_contact(db, body.contact_id, auth)
    owner_id = body.owner_user_id or auth.user_id
    ensure_optional_user(db, owner_id, auth)
    if body.source_id is not None:
        source = db.get(LeadSource, body.source_id)
        if source is None or source.organization_id != auth.organization_id:
            raise ApiError(
                status_code=400,
                code="invalid_source",
                message="Lead source not found in your organization",
            )

    lead = Lead(
        organization_id=auth.organization_id,
        title=body.title.strip(),
        status=status,
        company_id=body.company_id,
        contact_id=body.contact_id,
        source_id=body.source_id,
        owner_user_id=owner_id,
        notes=body.notes,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return LeadOut.model_validate(lead)


@router.patch("/{lead_id}", response_model=LeadOut)
def update_lead(
    lead_id: UUID,
    body: LeadUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise ApiError(status_code=404, code="not_found", message="Lead not found")
    assert_same_org(lead.organization_id, auth)
    assert_owner_access(lead.owner_user_id, auth, message="Lead not found")

    data = body.model_dump(exclude_unset=True)
    if "status" in data and data["status"] is not None:
        status = data["status"].lower()
        if status not in VALID_STATUSES:
            raise ApiError(
                status_code=400,
                code="invalid_status",
                message=f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}",
            )
        data["status"] = status
    if "company_id" in data:
        ensure_optional_company(db, data["company_id"], auth)
    if "contact_id" in data:
        ensure_optional_contact(db, data["contact_id"], auth)
    if "owner_user_id" in data:
        ensure_optional_user(db, data["owner_user_id"], auth)
        if (
            auth.role == UserRole.SALES_REP.value
            and data["owner_user_id"] is not None
            and data["owner_user_id"] != auth.user_id
        ):
            raise ApiError(
                status_code=403,
                code="forbidden",
                message="Sales Reps cannot reassign lead ownership",
            )
    if "source_id" in data and data["source_id"] is not None:
        source = db.get(LeadSource, data["source_id"])
        if source is None or source.organization_id != auth.organization_id:
            raise ApiError(
                status_code=400,
                code="invalid_source",
                message="Lead source not found in your organization",
            )
    if "title" in data and data["title"] is not None:
        data["title"] = data["title"].strip()

    changed = {
        key: {"from": getattr(lead, key), "to": value}
        for key, value in data.items()
        if key in _AUDIT_LEAD_FIELDS and getattr(lead, key) != value
    }
    for key, value in data.items():
        setattr(lead, key, value)

    if changed:
        details = {
            k: {
                "from": str(v["from"]) if v["from"] is not None else None,
                "to": str(v["to"]) if v["to"] is not None else None,
            }
            for k, v in changed.items()
        }
        write_audit(
            db,
            organization_id=auth.organization_id,
            actor_user_id=auth.user_id,
            entity_type="lead",
            entity_id=lead.id,
            action="update",
            summary=f"Lead updated ({', '.join(sorted(changed.keys()))})",
            details=details,
        )

    db.commit()
    db.refresh(lead)
    return LeadOut.model_validate(lead)


@router.delete("/{lead_id}", response_model=LeadOut)
def archive_lead(
    lead_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise ApiError(status_code=404, code="not_found", message="Lead not found")
    assert_same_org(lead.organization_id, auth)
    assert_owner_access(lead.owner_user_id, auth, message="Lead not found")
    lead.archived = True
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="lead",
        entity_id=lead.id,
        action="archive",
        summary="Lead archived",
        details={"archived": True},
    )
    db.commit()
    db.refresh(lead)
    return LeadOut.model_validate(lead)
