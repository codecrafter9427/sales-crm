"""Contacts — Milestone 1: org-scoped list/get only. Mutations Coming Soon."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.v1._stub import stub
from app.core.db import get_db
from app.core.deps import AuthContext, assert_same_org, get_current_user
from app.core.errors import ApiError
from app.models import Contact
from app.schemas.contacts import ContactListItem, ContactListResponse

router = APIRouter()


@router.get("", response_model=ContactListResponse)
def list_contacts(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactListResponse:
    """Org-scoped contact list — demonstrates tenant isolation for M1."""
    filters = [
        Contact.organization_id == auth.organization_id,
        Contact.archived.is_(False),
    ]
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Contact.first_name.ilike(term),
                Contact.last_name.ilike(term),
                Contact.email.ilike(term),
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
    return ContactListItem.model_validate(contact)


@router.post("")
def create_contact():
    return stub("Contacts create")
