"""Contacts — org-scoped CRUD."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import ensure_optional_company, ensure_optional_user
from app.core.db import get_db
from app.core.deps import AuthContext, assert_same_org, get_current_user
from app.core.errors import ApiError
from app.models import Contact, UserRole
from app.schemas.contacts import (
    ContactCreateRequest,
    ContactListItem,
    ContactListResponse,
    ContactUpdateRequest,
)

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

    data = body.model_dump(exclude_unset=True)
    if "company_id" in data:
        ensure_optional_company(db, data["company_id"], auth)
    if "owner_user_id" in data:
        ensure_optional_user(db, data["owner_user_id"], auth)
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
    contact.archived = True
    db.commit()
    db.refresh(contact)
    return ContactListItem.model_validate(contact)
