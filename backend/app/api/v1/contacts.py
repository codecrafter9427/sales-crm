"""Contacts — org-scoped CRUD, duplicates, CSV import/export."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import ensure_optional_company, ensure_optional_user
from app.core.db import get_db
from app.core.deps import (
    AuthContext,
    assert_owner_access,
    assert_same_org,
    get_current_user,
)
from app.core.errors import ApiError
from app.models import (
    Activity,
    AuditEvent,
    Contact,
    Deal,
    Lead,
    Task,
    UserRole,
)
from app.schemas.contacts import (
    ContactCreateRequest,
    ContactListItem,
    ContactListResponse,
    ContactUpdateRequest,
)
from app.schemas.duplicates import (
    ContactMergeRequest,
    ContactMergeResponse,
    CsvImportResult,
    DuplicateListResponse,
    DuplicateMatch,
)
from app.services.audit import write_audit
from app.services.csv_io import (
    CONTACT_EXPORT_FIELDS,
    CONTACT_IMPORT_FIELDS,
    CSV_MAX_BYTES,
    parse_csv,
    rows_to_csv,
)
from app.services.duplicates import find_duplicate_groups

router = APIRouter()


@router.get("", response_model=ContactListResponse)
def list_contacts(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    company_id: UUID | None = Query(None),
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactListResponse:
    filters = [Contact.organization_id == auth.organization_id]
    if not include_archived:
        filters.append(Contact.archived.is_(False))
    if company_id is not None:
        filters.append(Contact.company_id == company_id)
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Contact.owner_user_id == auth.user_id)
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Contact.first_name.ilike(term),
                Contact.last_name.ilike(term),
                Contact.email.ilike(term),
                Contact.phone.ilike(term),
            )
        )

    total = db.scalar(select(func.count()).select_from(Contact).where(*filters)) or 0
    rows = db.scalars(
        select(Contact)
        .where(*filters)
        .order_by(Contact.last_name, Contact.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return ContactListResponse(
        items=[ContactListItem.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )


@router.get("/duplicates", response_model=DuplicateListResponse)
def list_duplicate_contacts(
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DuplicateListResponse:
    owner_filter = (
        auth.user_id if auth.role == UserRole.SALES_REP.value else None
    )
    groups = find_duplicate_groups(
        db,
        auth.organization_id,
        owner_user_id=owner_filter,
    )
    return DuplicateListResponse(
        groups=[
            DuplicateMatch(
                match_on=match_on,
                match_value=match_value,
                contacts=[ContactListItem.model_validate(c) for c in members],
            )
            for match_on, match_value, members in groups
        ],
        organization_id=auth.organization_id,
    )


@router.post("/merge", response_model=ContactMergeResponse)
def merge_contacts(
    body: ContactMergeRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactMergeResponse:
    if body.primary_id == body.secondary_id:
        raise ApiError(
            status_code=400,
            code="invalid_merge",
            message="Primary and secondary contacts must differ",
        )

    primary = db.get(Contact, body.primary_id)
    secondary = db.get(Contact, body.secondary_id)
    if primary is None or secondary is None:
        raise ApiError(status_code=404, code="not_found", message="Contact not found")
    assert_same_org(primary.organization_id, auth)
    assert_same_org(secondary.organization_id, auth)

    if auth.role == UserRole.SALES_REP.value:
        if primary.owner_user_id != auth.user_id or secondary.owner_user_id != auth.user_id:
            raise ApiError(
                status_code=403,
                code="forbidden",
                message="Sales Rep can only merge owned contacts",
            )

    reassigned = {"leads": 0, "deals": 0, "activities": 0, "tasks": 0}

    for lead in db.scalars(
        select(Lead).where(Lead.contact_id == secondary.id)
    ).all():
        lead.contact_id = primary.id
        reassigned["leads"] += 1

    for deal in db.scalars(
        select(Deal).where(Deal.contact_id == secondary.id)
    ).all():
        deal.contact_id = primary.id
        reassigned["deals"] += 1

    for activity in db.scalars(
        select(Activity).where(Activity.contact_id == secondary.id)
    ).all():
        activity.contact_id = primary.id
        reassigned["activities"] += 1

    for task in db.scalars(
        select(Task).where(Task.contact_id == secondary.id)
    ).all():
        task.contact_id = primary.id
        reassigned["tasks"] += 1

    if body.fill_empty_from_secondary:
        for field in ("email", "phone", "title", "notes", "company_id"):
            if getattr(primary, field) in (None, "") and getattr(secondary, field) not in (
                None,
                "",
            ):
                setattr(primary, field, getattr(secondary, field))

    # Archive secondary — never hard-delete
    secondary.archived = True
    secondary.notes = (
        f"[Merged into {primary.id}] {secondary.notes or ''}"
    ).strip()

    db.add(
        AuditEvent(
            organization_id=auth.organization_id,
            actor_user_id=auth.user_id,
            entity_type="contact",
            entity_id=primary.id,
            action="merge",
            summary=f"Merged contact {secondary.id} into {primary.id}",
            details_json=json.dumps(
                {
                    "primary_id": str(primary.id),
                    "secondary_id": str(secondary.id),
                    "reassigned": reassigned,
                }
            ),
        )
    )
    db.commit()
    db.refresh(primary)
    db.refresh(secondary)

    return ContactMergeResponse(
        primary=ContactListItem.model_validate(primary),
        secondary=ContactListItem.model_validate(secondary),
        reassigned=reassigned,
        message="Secondary contact archived; related records reassigned. Nothing was deleted.",
    )


@router.get("/export")
def export_contacts_csv(
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    filters = [Contact.organization_id == auth.organization_id]
    if not include_archived:
        filters.append(Contact.archived.is_(False))
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Contact.owner_user_id == auth.user_id)

    rows = db.scalars(
        select(Contact)
        .where(*filters)
        .order_by(Contact.last_name, Contact.first_name)
    ).all()

    payload = rows_to_csv(
        CONTACT_EXPORT_FIELDS,
        [
            {
                "id": str(c.id),
                "first_name": c.first_name,
                "last_name": c.last_name,
                "email": c.email,
                "phone": c.phone,
                "title": c.title,
                "company_id": str(c.company_id) if c.company_id else "",
                "notes": c.notes,
                "archived": str(c.archived).lower(),
            }
            for c in rows
        ],
    )
    return Response(
        content=payload,
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="contacts.csv"',
        },
    )


@router.post("/import", response_model=CsvImportResult)
async def import_contacts_csv(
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
        first = row.get("first_name", "").strip()
        last = row.get("last_name", "").strip()
        if not first or not last:
            skipped += 1
            errors.append(f"Row {idx}: first_name and last_name are required")
            continue
        contact = Contact(
            organization_id=auth.organization_id,
            owner_user_id=auth.user_id,
            first_name=first[:100],
            last_name=last[:100],
            email=(row.get("email") or None),
            phone=(row.get("phone") or None),
            title=(row.get("title") or None) or None,
            notes=(row.get("notes") or None) or None,
        )
        if contact.email:
            contact.email = contact.email.strip()[:320] or None
        if contact.phone:
            contact.phone = contact.phone.strip()[:50] or None
        if contact.title:
            contact.title = contact.title[:120]
        db.add(contact)
        db.flush()
        created_ids.append(contact.id)
        created += 1

    db.commit()
    # Silence unused import fields constant for documentation symmetry
    _ = CONTACT_IMPORT_FIELDS
    return CsvImportResult(
        created=created,
        skipped=skipped,
        errors=errors[:50],
        created_ids=created_ids,
    )


@router.get("/{contact_id}", response_model=ContactListItem)
def get_contact(
    contact_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactListItem:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise ApiError(status_code=404, code="not_found", message="Contact not found")
    assert_same_org(contact.organization_id, auth)
    if (
        auth.role == UserRole.SALES_REP.value
        and contact.owner_user_id != auth.user_id
    ):
        raise ApiError(status_code=404, code="not_found", message="Contact not found")
    return ContactListItem.model_validate(contact)


@router.post("", response_model=ContactListItem, status_code=201)
def create_contact(
    body: ContactCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactListItem:
    ensure_optional_company(db, body.company_id, auth)
    owner_id = body.owner_user_id or auth.user_id
    ensure_optional_user(db, owner_id, auth)

    contact = Contact(
        organization_id=auth.organization_id,
        company_id=body.company_id,
        owner_user_id=owner_id,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        email=body.email.strip() if body.email else None,
        phone=body.phone.strip() if body.phone else None,
        title=body.title,
        notes=body.notes,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return ContactListItem.model_validate(contact)


@router.patch("/{contact_id}", response_model=ContactListItem)
def update_contact(
    contact_id: UUID,
    body: ContactUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactListItem:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise ApiError(status_code=404, code="not_found", message="Contact not found")
    assert_same_org(contact.organization_id, auth)
    assert_owner_access(contact.owner_user_id, auth, message="Contact not found")

    data = body.model_dump(exclude_unset=True)
    if "company_id" in data:
        ensure_optional_company(db, data["company_id"], auth)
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
                message="Sales Reps cannot reassign contact ownership",
            )
    if "first_name" in data and data["first_name"] is not None:
        data["first_name"] = data["first_name"].strip()
    if "last_name" in data and data["last_name"] is not None:
        data["last_name"] = data["last_name"].strip()
    if "email" in data and isinstance(data["email"], str):
        data["email"] = data["email"].strip() or None
    if "phone" in data and isinstance(data["phone"], str):
        data["phone"] = data["phone"].strip() or None

    for key, value in data.items():
        setattr(contact, key, value)

    db.commit()
    db.refresh(contact)
    return ContactListItem.model_validate(contact)


@router.delete("/{contact_id}", response_model=ContactListItem)
def archive_contact(
    contact_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactListItem:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise ApiError(status_code=404, code="not_found", message="Contact not found")
    assert_same_org(contact.organization_id, auth)
    assert_owner_access(contact.owner_user_id, auth, message="Contact not found")
    contact.archived = True
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="contact",
        entity_id=contact.id,
        action="archive",
        summary="Contact archived",
        details={"archived": True},
    )
    db.commit()
    db.refresh(contact)
    return ContactListItem.model_validate(contact)
