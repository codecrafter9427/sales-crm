"""Companies — org-scoped CRUD."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import AuthContext, assert_same_org, get_current_user
from app.core.errors import ApiError
from app.models import Company
from app.schemas.companies import (
    CompanyCreateRequest,
    CompanyListResponse,
    CompanyOut,
    CompanyUpdateRequest,
)

router = APIRouter()


@router.get("", response_model=CompanyListResponse)
def list_companies(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyListResponse:
    filters = [Company.organization_id == auth.organization_id]
    if not include_archived:
        filters.append(Company.archived.is_(False))
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Company.name.ilike(term),
                Company.domain.ilike(term),
                Company.industry.ilike(term),
            )
        )

    total = db.scalar(select(func.count()).select_from(Company).where(*filters)) or 0
    rows = db.scalars(
        select(Company)
        .where(*filters)
        .order_by(Company.name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return CompanyListResponse(
        items=[CompanyOut.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )


@router.get("/{company_id}", response_model=CompanyOut)
def get_company(
    company_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyOut:
    company = db.get(Company, company_id)
    if company is None:
        raise ApiError(status_code=404, code="not_found", message="Company not found")
    assert_same_org(company.organization_id, auth)
    return CompanyOut.model_validate(company)


@router.post("", response_model=CompanyOut, status_code=201)
def create_company(
    body: CompanyCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyOut:
    company = Company(
        organization_id=auth.organization_id,
        name=body.name.strip(),
        domain=body.domain,
        industry=body.industry,
        phone=body.phone,
        website=body.website,
        address=body.address,
        notes=body.notes,
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


@router.patch("/{company_id}", response_model=CompanyOut)
def update_company(
    company_id: UUID,
    body: CompanyUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyOut:
    company = db.get(Company, company_id)
    if company is None:
        raise ApiError(status_code=404, code="not_found", message="Company not found")
    assert_same_org(company.organization_id, auth)

    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for key, value in data.items():
        setattr(company, key, value)

    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


@router.delete("/{company_id}", response_model=CompanyOut)
def archive_company(
    company_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyOut:
    company = db.get(Company, company_id)
    if company is None:
        raise ApiError(status_code=404, code="not_found", message="Company not found")
    assert_same_org(company.organization_id, auth)
    company.archived = True
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)
