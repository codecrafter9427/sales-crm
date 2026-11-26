"""Leads — org-scoped CRUD with list filters."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import (
    ensure_optional_company,
    ensure_optional_contact,
    ensure_optional_user,
)
from app.core.db import get_db
from app.core.deps import AuthContext, assert_same_org, get_current_user
from app.core.errors import ApiError
from app.models import Lead, LeadSource, LeadStatus, UserRole
from app.schemas.leads import (
    LeadCreateRequest,
    LeadListResponse,
    LeadOut,
    LeadUpdateRequest,
)

router = APIRouter()

VALID_STATUSES = {s.value for s in LeadStatus}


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

    for key, value in data.items():
        setattr(lead, key, value)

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
    lead.archived = True
    db.commit()
    db.refresh(lead)
    return LeadOut.model_validate(lead)
