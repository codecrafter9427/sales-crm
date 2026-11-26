"""Tasks — org-scoped CRUD with today filter."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import (
    ensure_optional_contact,
    ensure_optional_user,
    get_org_deal,
    get_org_lead,
)
from app.core.db import get_db
from app.core.deps import AuthContext, assert_same_org, get_current_user
from app.core.errors import ApiError
from app.models import Task, TaskPriority, TaskStatus, UserRole
from app.schemas.tasks import (
    TaskCreateRequest,
    TaskListResponse,
    TaskOut,
    TaskUpdateRequest,
)

router = APIRouter()

VALID_PRIORITIES = {p.value for p in TaskPriority}
VALID_STATUSES = {s.value for s in TaskStatus}


@router.get("", response_model=TaskListResponse)
def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status: str | None = Query(None),
    lead_id: UUID | None = Query(None),
    deal_id: UUID | None = Query(None),
    contact_id: UUID | None = Query(None),
    assignee_user_id: UUID | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskListResponse:
    filters = [Task.organization_id == auth.organization_id]
    if status:
        filters.append(Task.status == status)
    if lead_id:
        filters.append(Task.lead_id == lead_id)
    if deal_id:
        filters.append(Task.deal_id == deal_id)
    if contact_id:
        filters.append(Task.contact_id == contact_id)
    if assignee_user_id:
        filters.append(Task.assignee_user_id == assignee_user_id)
    if auth.role == UserRole.SALES_REP.value:
        filters.append(
            or_(
                Task.assignee_user_id == auth.user_id,
                Task.created_by_user_id == auth.user_id,
            )
        )

    total = db.scalar(select(func.count()).select_from(Task).where(*filters)) or 0
    rows = db.scalars(
        select(Task)
        .where(*filters)
        .order_by(Task.due_at.asc().nullslast(), Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return TaskListResponse(
        items=[TaskOut.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )


@router.get("/today", response_model=TaskListResponse)
def today_tasks(
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskListResponse:
    now = datetime.now(UTC)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    filters = [
        Task.organization_id == auth.organization_id,
        Task.status == TaskStatus.OPEN.value,
        Task.due_at.is_not(None),
        Task.due_at < end,
    ]
    if auth.role == UserRole.SALES_REP.value:
        filters.append(
            or_(
                Task.assignee_user_id == auth.user_id,
                Task.created_by_user_id == auth.user_id,
            )
        )

    rows = db.scalars(
        select(Task).where(*filters).order_by(Task.due_at.asc())
    ).all()
    return TaskListResponse(
        items=[TaskOut.model_validate(r) for r in rows],
        page=1,
        page_size=len(rows) or 1,
        total=len(rows),
        organization_id=auth.organization_id,
    )


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    task = db.get(Task, task_id)
    if task is None:
        raise ApiError(status_code=404, code="not_found", message="Task not found")
    assert_same_org(task.organization_id, auth)
    return TaskOut.model_validate(task)


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    body: TaskCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    priority = body.priority.lower()
    if priority not in VALID_PRIORITIES:
        raise ApiError(
            status_code=400,
            code="invalid_priority",
            message=f"Priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}",
        )
    if body.lead_id:
        get_org_lead(db, body.lead_id, auth)
    if body.deal_id:
        get_org_deal(db, body.deal_id, auth)
    ensure_optional_contact(db, body.contact_id, auth)
    assignee = body.assignee_user_id or auth.user_id
    ensure_optional_user(db, assignee, auth)

    task = Task(
        organization_id=auth.organization_id,
        title=body.title.strip(),
        description=body.description,
        due_at=body.due_at,
        priority=priority,
        status=TaskStatus.OPEN.value,
        assignee_user_id=assignee,
        created_by_user_id=auth.user_id,
        lead_id=body.lead_id,
        deal_id=body.deal_id,
        contact_id=body.contact_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: UUID,
    body: TaskUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    task = db.get(Task, task_id)
    if task is None:
        raise ApiError(status_code=404, code="not_found", message="Task not found")
    assert_same_org(task.organization_id, auth)

    data = body.model_dump(exclude_unset=True)
    if "priority" in data and data["priority"] is not None:
        priority = data["priority"].lower()
        if priority not in VALID_PRIORITIES:
            raise ApiError(
                status_code=400,
                code="invalid_priority",
                message=f"Priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}",
            )
        data["priority"] = priority
    if "status" in data and data["status"] is not None:
        status = data["status"].lower()
        if status not in VALID_STATUSES:
            raise ApiError(
                status_code=400,
                code="invalid_status",
                message=f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}",
            )
        data["status"] = status
        if status == TaskStatus.COMPLETED.value:
            data["completed_at"] = datetime.now(UTC)
        elif status == TaskStatus.OPEN.value:
            data["completed_at"] = None
    if "assignee_user_id" in data:
        ensure_optional_user(db, data["assignee_user_id"], auth)
    if "lead_id" in data and data["lead_id"] is not None:
        get_org_lead(db, data["lead_id"], auth)
    if "deal_id" in data and data["deal_id"] is not None:
        get_org_deal(db, data["deal_id"], auth)
    if "contact_id" in data:
        ensure_optional_contact(db, data["contact_id"], auth)
    if "title" in data and data["title"] is not None:
        data["title"] = data["title"].strip()

    for key, value in data.items():
        setattr(task, key, value)

    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)
