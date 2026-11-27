"""Saved views CRUD — org + owner scoped filter presets."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import AuthContext, assert_same_org, get_current_user
from app.core.errors import ApiError
from app.models import SavedView
from app.schemas.saved_views import (
    ENTITY_TYPES,
    SavedViewCreateRequest,
    SavedViewListResponse,
    SavedViewOut,
    SavedViewUpdateRequest,
)
from app.services.audit import write_audit

router = APIRouter()


def _filters_dict(raw: str) -> dict:
    try:
        data = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _to_out(view: SavedView) -> SavedViewOut:
    return SavedViewOut(
        id=view.id,
        organization_id=view.organization_id,
        owner_user_id=view.owner_user_id,
        name=view.name,
        entity_type=view.entity_type,
        filters=_filters_dict(view.filters_json),
        sort=view.sort,
        is_default=view.is_default,
        created_at=view.created_at,
        updated_at=view.updated_at,
    )


def _get_owned_view(
    db: Session, view_id: UUID, auth: AuthContext
) -> SavedView:
    view = db.get(SavedView, view_id)
    if view is None:
        raise ApiError(status_code=404, code="not_found", message="Saved view not found")
    assert_same_org(view.organization_id, auth)
    if view.owner_user_id != auth.user_id:
        raise ApiError(status_code=404, code="not_found", message="Saved view not found")
    return view


def _clear_default(
    db: Session, *, auth: AuthContext, entity_type: str, except_id: UUID | None = None
) -> None:
    q = select(SavedView).where(
        SavedView.organization_id == auth.organization_id,
        SavedView.owner_user_id == auth.user_id,
        SavedView.entity_type == entity_type,
        SavedView.is_default.is_(True),
    )
    for row in db.scalars(q).all():
        if except_id is not None and row.id == except_id:
            continue
        row.is_default = False


@router.get("", response_model=SavedViewListResponse)
def list_saved_views(
    entity_type: str | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedViewListResponse:
    if entity_type is not None and entity_type not in ENTITY_TYPES:
        raise ApiError(
            status_code=422,
            code="validation_error",
            message="Invalid entity_type",
            details={"allowed": list(ENTITY_TYPES)},
        )
    filters = [
        SavedView.organization_id == auth.organization_id,
        SavedView.owner_user_id == auth.user_id,
    ]
    if entity_type:
        filters.append(SavedView.entity_type == entity_type)
    rows = db.scalars(
        select(SavedView).where(*filters).order_by(SavedView.name)
    ).all()
    return SavedViewListResponse(
        items=[_to_out(r) for r in rows],
        organization_id=auth.organization_id,
    )


@router.post("", response_model=SavedViewOut, status_code=201)
def create_saved_view(
    body: SavedViewCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedViewOut:
    if body.is_default:
        _clear_default(db, auth=auth, entity_type=body.entity_type)
    view = SavedView(
        organization_id=auth.organization_id,
        owner_user_id=auth.user_id,
        name=body.name,
        entity_type=body.entity_type,
        filters_json=json.dumps(body.filters),
        sort=body.sort,
        is_default=body.is_default,
    )
    db.add(view)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(
            status_code=409,
            code="duplicate_name",
            message="A saved view with this name already exists for this entity",
        ) from exc
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="saved_view",
        entity_id=view.id,
        action="create",
        summary=f"Created saved view '{view.name}' ({view.entity_type})",
        details={"entity_type": view.entity_type, "name": view.name},
    )
    db.commit()
    db.refresh(view)
    return _to_out(view)


@router.get("/{view_id}", response_model=SavedViewOut)
def get_saved_view(
    view_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedViewOut:
    return _to_out(_get_owned_view(db, view_id, auth))


@router.patch("/{view_id}", response_model=SavedViewOut)
def update_saved_view(
    view_id: UUID,
    body: SavedViewUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedViewOut:
    view = _get_owned_view(db, view_id, auth)
    if body.name is not None:
        view.name = body.name
    if body.filters is not None:
        view.filters_json = json.dumps(body.filters)
    if body.sort is not None:
        view.sort = body.sort
    if body.is_default is True:
        _clear_default(
            db, auth=auth, entity_type=view.entity_type, except_id=view.id
        )
        view.is_default = True
    elif body.is_default is False:
        view.is_default = False
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(
            status_code=409,
            code="duplicate_name",
            message="A saved view with this name already exists for this entity",
        ) from exc
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="saved_view",
        entity_id=view.id,
        action="update",
        summary=f"Updated saved view '{view.name}'",
    )
    db.commit()
    db.refresh(view)
    return _to_out(view)


@router.delete("/{view_id}", status_code=204)
def delete_saved_view(
    view_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    view = _get_owned_view(db, view_id, auth)
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="saved_view",
        entity_id=view.id,
        action="delete",
        summary=f"Deleted saved view '{view.name}'",
        details={"entity_type": view.entity_type, "name": view.name},
    )
    db.delete(view)
    db.commit()
