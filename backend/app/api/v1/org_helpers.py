"""Shared org-scoped lookup helpers for CRM mutations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.deps import AuthContext, assert_owner_access, assert_same_org
from app.core.errors import ApiError
from app.models import Company, Contact, Deal, Lead, Pipeline, PipelineStage, User


def get_org_company(
    db: Session, company_id: UUID, auth: AuthContext
) -> Company:
    company = db.get(Company, company_id)
    if company is None:
        raise ApiError(status_code=404, code="not_found", message="Company not found")
    assert_same_org(company.organization_id, auth)
    return company


def get_org_contact(
    db: Session,
    contact_id: UUID,
    auth: AuthContext,
    *,
    enforce_owner: bool = False,
) -> Contact:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise ApiError(status_code=404, code="not_found", message="Contact not found")
    assert_same_org(contact.organization_id, auth)
    if enforce_owner:
        assert_owner_access(contact.owner_user_id, auth, message="Contact not found")
    return contact


def get_org_lead(
    db: Session,
    lead_id: UUID,
    auth: AuthContext,
    *,
    enforce_owner: bool = True,
) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise ApiError(status_code=404, code="not_found", message="Lead not found")
    assert_same_org(lead.organization_id, auth)
    if enforce_owner:
        assert_owner_access(lead.owner_user_id, auth, message="Lead not found")
    return lead


def get_org_deal(
    db: Session,
    deal_id: UUID,
    auth: AuthContext,
    *,
    enforce_owner: bool = True,
) -> Deal:
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise ApiError(status_code=404, code="not_found", message="Deal not found")
    assert_same_org(deal.organization_id, auth)
    if enforce_owner:
        assert_owner_access(deal.owner_user_id, auth, message="Deal not found")
    return deal


def get_org_pipeline(
    db: Session, pipeline_id: UUID, auth: AuthContext
) -> Pipeline:
    pipeline = db.get(Pipeline, pipeline_id)
    if pipeline is None:
        raise ApiError(status_code=404, code="not_found", message="Pipeline not found")
    assert_same_org(pipeline.organization_id, auth)
    return pipeline


def get_org_stage(
    db: Session, stage_id: UUID, auth: AuthContext, pipeline_id: UUID | None = None
) -> PipelineStage:
    stage = db.get(PipelineStage, stage_id)
    if stage is None:
        raise ApiError(status_code=404, code="not_found", message="Stage not found")
    assert_same_org(stage.organization_id, auth)
    if pipeline_id is not None and stage.pipeline_id != pipeline_id:
        raise ApiError(
            status_code=400,
            code="invalid_stage",
            message="Stage does not belong to the deal pipeline",
        )
    return stage


def ensure_optional_company(
    db: Session, company_id: UUID | None, auth: AuthContext
) -> None:
    if company_id is not None:
        get_org_company(db, company_id, auth)


def ensure_optional_contact(
    db: Session, contact_id: UUID | None, auth: AuthContext
) -> None:
    if contact_id is not None:
        get_org_contact(db, contact_id, auth)


def ensure_optional_user(
    db: Session, user_id: UUID | None, auth: AuthContext
) -> None:
    if user_id is None:
        return
    user = db.get(User, user_id)
    if user is None or user.organization_id != auth.organization_id:
        raise ApiError(
            status_code=400,
            code="invalid_user",
            message="Owner/assignee must belong to your organization",
        )
