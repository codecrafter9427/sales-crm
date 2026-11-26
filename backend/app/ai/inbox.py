"""Rules-first Next-best-action Inbox — overdue tasks, stale deals, leads without next step."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Activity,
    Deal,
    Lead,
    LeadStatus,
    PipelineStage,
    Task,
    TaskStatus,
    UserRole,
)

DEFAULT_STALE_DAYS = 14

KIND_RANK = {
    "overdue_task": 0,
    "stale_deal": 1,
    "lead_no_next_step": 2,
}

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


@dataclass
class InboxItem:
    id: str
    kind: str
    title: str
    priority: str
    reason: str
    suggested_action: str = "create_task"
    lead_id: str | None = None
    deal_id: str | None = None
    task_id: str | None = None
    contact_id: str | None = None
    due_at: str | None = None
    score: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def reason_overdue_task(*, title: str, due_at: datetime, now: datetime) -> str:
    due = due_at if due_at.tzinfo else due_at.replace(tzinfo=UTC)
    days = max(1, (now - due).days)
    return (
        f'Task "{title}" was due {days} day(s) ago and remains incomplete.'
    )


def reason_stale_deal(
    *, name: str, stage_name: str, days_inactive: int
) -> str:
    return (
        f'Deal "{name}" in {stage_name} has had no activity for '
        f"{days_inactive}+ days while still open."
    )


def reason_lead_no_next_step(*, title: str) -> str:
    return f'Lead "{title}" has no open task or scheduled follow-up.'


def prioritize_items(items: list[InboxItem]) -> list[InboxItem]:
    """Stable ranking: overdue → stale deal → lead without next step; then priority."""

    def sort_key(item: InboxItem) -> tuple[int, int, int, str]:
        return (
            KIND_RANK.get(item.kind, 99),
            PRIORITY_RANK.get(item.priority, 99),
            -item.score,
            item.title.lower(),
        )

    return sorted(items, key=sort_key)


def _rep_task_filter(user_id: UUID):
    return or_(
        Task.assignee_user_id == user_id,
        Task.created_by_user_id == user_id,
    )


def collect_overdue_tasks(
    db: Session,
    *,
    organization_id: UUID,
    role: str,
    user_id: UUID,
    now: datetime,
) -> list[InboxItem]:
    filters = [
        Task.organization_id == organization_id,
        Task.status == TaskStatus.OPEN.value,
        Task.due_at.is_not(None),
        Task.due_at < now,
    ]
    if role == UserRole.SALES_REP.value:
        filters.append(_rep_task_filter(user_id))

    rows = db.scalars(select(Task).where(*filters).order_by(Task.due_at.asc())).all()
    items: list[InboxItem] = []
    for task in rows:
        due = task.due_at
        assert due is not None
        days_overdue = max(1, (now - (due if due.tzinfo else due.replace(tzinfo=UTC))).days)
        items.append(
            InboxItem(
                id=f"overdue-task-{task.id}",
                kind="overdue_task",
                title=task.title,
                priority="high" if days_overdue >= 2 or task.priority == "high" else "medium",
                reason=reason_overdue_task(title=task.title, due_at=due, now=now),
                lead_id=str(task.lead_id) if task.lead_id else None,
                deal_id=str(task.deal_id) if task.deal_id else None,
                task_id=str(task.id),
                contact_id=str(task.contact_id) if task.contact_id else None,
                due_at=due.isoformat(),
                score=days_overdue * 10,
            )
        )
    return items


def collect_stale_deals(
    db: Session,
    *,
    organization_id: UUID,
    role: str,
    user_id: UUID,
    now: datetime,
    stale_days: int = DEFAULT_STALE_DAYS,
) -> list[InboxItem]:
    cutoff = now - timedelta(days=stale_days)
    filters = [
        Deal.organization_id == organization_id,
        Deal.archived.is_(False),
    ]
    if role == UserRole.SALES_REP.value:
        filters.append(Deal.owner_user_id == user_id)

    deals = db.scalars(
        select(Deal)
        .options(joinedload(Deal.stage))
        .where(*filters)
    ).unique().all()

    items: list[InboxItem] = []
    for deal in deals:
        stage: PipelineStage | None = deal.stage
        if stage is None or stage.is_won or stage.is_lost:
            continue

        last_activity = db.scalar(
            select(Activity.occurred_at)
            .where(
                Activity.organization_id == organization_id,
                Activity.deal_id == deal.id,
            )
            .order_by(Activity.occurred_at.desc())
            .limit(1)
        )
        # Fall back to deal.updated_at when no activity is logged
        last_touch = last_activity or deal.updated_at
        if last_touch.tzinfo is None:
            last_touch = last_touch.replace(tzinfo=UTC)
        if last_touch >= cutoff:
            continue

        days_inactive = max(stale_days, (now - last_touch).days)
        stage_name = stage.name if stage else "open"
        items.append(
            InboxItem(
                id=f"stale-deal-{deal.id}",
                kind="stale_deal",
                title=deal.name,
                priority="medium",
                reason=reason_stale_deal(
                    name=deal.name,
                    stage_name=stage_name,
                    days_inactive=days_inactive,
                ),
                deal_id=str(deal.id),
                contact_id=str(deal.contact_id) if deal.contact_id else None,
                score=days_inactive,
            )
        )
    return items


def collect_leads_without_next_step(
    db: Session,
    *,
    organization_id: UUID,
    role: str,
    user_id: UUID,
) -> list[InboxItem]:
    closed = {LeadStatus.DISQUALIFIED.value, LeadStatus.CONVERTED.value}
    filters = [
        Lead.organization_id == organization_id,
        Lead.archived.is_(False),
        Lead.status.notin_(closed),
    ]
    if role == UserRole.SALES_REP.value:
        filters.append(Lead.owner_user_id == user_id)

    leads = db.scalars(select(Lead).where(*filters)).all()
    items: list[InboxItem] = []
    for lead in leads:
        open_task = db.scalar(
            select(Task.id).where(
                Task.organization_id == organization_id,
                Task.lead_id == lead.id,
                Task.status == TaskStatus.OPEN.value,
            ).limit(1)
        )
        if open_task is not None:
            continue
        items.append(
            InboxItem(
                id=f"lead-no-step-{lead.id}",
                kind="lead_no_next_step",
                title=lead.title,
                priority="medium",
                reason=reason_lead_no_next_step(title=lead.title),
                lead_id=str(lead.id),
                contact_id=str(lead.contact_id) if lead.contact_id else None,
                score=1,
            )
        )
    return items


def build_next_actions(
    db: Session,
    *,
    organization_id: UUID,
    role: str,
    user_id: UUID,
    stale_days: int = DEFAULT_STALE_DAYS,
    now: datetime | None = None,
    limit: int = 50,
) -> list[InboxItem]:
    """Collect and prioritize inbox items for the caller's organization."""
    clock = now or datetime.now(UTC)
    items = (
        collect_overdue_tasks(
            db,
            organization_id=organization_id,
            role=role,
            user_id=user_id,
            now=clock,
        )
        + collect_stale_deals(
            db,
            organization_id=organization_id,
            role=role,
            user_id=user_id,
            now=clock,
            stale_days=stale_days,
        )
        + collect_leads_without_next_step(
            db,
            organization_id=organization_id,
            role=role,
            user_id=user_id,
        )
    )
    ranked = prioritize_items(items)
    return ranked[:limit]
