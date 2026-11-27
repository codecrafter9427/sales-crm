"""Deterministic, pure report calculations (no DB / no I/O)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable
from uuid import UUID


def safe_rate(numerator: int, denominator: int, *, digits: int = 4) -> float:
    """Return numerator/denominator rounded to `digits`, or 0.0 when denom is 0."""
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, digits)


def normalize_reason(raw: str | None) -> str:
    """Trim + casefold for grouping free-text won/lost reasons."""
    if raw is None:
        return ""
    return raw.strip().casefold()


@dataclass(frozen=True)
class StageInput:
    stage_id: UUID
    stage_name: str
    position: int
    is_won: bool
    is_lost: bool


@dataclass(frozen=True)
class DealAmountInput:
    stage_id: UUID
    amount: Decimal
    owner_user_id: UUID | None = None
    won_reason: str | None = None
    lost_reason: str | None = None


@dataclass(frozen=True)
class StageConversionCalc:
    stage_id: UUID
    stage_name: str
    position: int
    is_won: bool
    is_lost: bool
    deal_count: int
    total_amount: Decimal
    share_of_pipeline: float


@dataclass(frozen=True)
class PipelineTotals:
    open_pipeline_value: Decimal
    won_total: Decimal
    lost_total: Decimal
    open_deal_count: int
    won_deal_count: int
    lost_deal_count: int


def calc_stage_conversion(
    stages: Iterable[StageInput],
    deals: Iterable[DealAmountInput],
) -> tuple[list[StageConversionCalc], PipelineTotals]:
    stage_list = sorted(stages, key=lambda s: s.position)
    by_stage: dict[UUID, list[DealAmountInput]] = defaultdict(list)
    for deal in deals:
        by_stage[deal.stage_id].append(deal)

    total_deals = sum(len(v) for v in by_stage.values()) or 0
    denom = total_deals if total_deals > 0 else 1

    rows: list[StageConversionCalc] = []
    open_value = Decimal("0")
    won_total = Decimal("0")
    lost_total = Decimal("0")
    open_n = won_n = lost_n = 0

    for stage in stage_list:
        members = by_stage.get(stage.stage_id, [])
        amount = sum((d.amount for d in members), Decimal("0"))
        count = len(members)
        if stage.is_won:
            won_total += amount
            won_n += count
        elif stage.is_lost:
            lost_total += amount
            lost_n += count
        else:
            open_value += amount
            open_n += count
        rows.append(
            StageConversionCalc(
                stage_id=stage.stage_id,
                stage_name=stage.stage_name,
                position=stage.position,
                is_won=stage.is_won,
                is_lost=stage.is_lost,
                deal_count=count,
                total_amount=amount,
                share_of_pipeline=safe_rate(count, denom),
            )
        )

    totals = PipelineTotals(
        open_pipeline_value=open_value,
        won_total=won_total,
        lost_total=lost_total,
        open_deal_count=open_n,
        won_deal_count=won_n,
        lost_deal_count=lost_n,
    )
    return rows, totals


@dataclass(frozen=True)
class LeadSourceInput:
    lead_id: UUID
    source_id: UUID | None
    source_name: str | None
    status: str
    owner_user_id: UUID | None = None


@dataclass(frozen=True)
class SourceConversionCalc:
    source_id: UUID | None
    source_name: str
    lead_count: int
    by_status: dict[str, int]
    converted_count: int
    conversion_rate: float


def calc_source_conversion(
    leads: Iterable[LeadSourceInput],
    *,
    converted_status: str = "converted",
) -> list[SourceConversionCalc]:
    """Lead-centric conversion by source (not deal revenue)."""
    groups: dict[tuple[UUID | None, str], list[LeadSourceInput]] = defaultdict(list)
    for lead in leads:
        name = lead.source_name or "Unspecified"
        groups[(lead.source_id, name)].append(lead)

    rows: list[SourceConversionCalc] = []
    for (source_id, source_name), members in sorted(
        groups.items(), key=lambda item: item[0][1].casefold()
    ):
        by_status: dict[str, int] = defaultdict(int)
        for lead in members:
            by_status[lead.status] += 1
        converted = by_status.get(converted_status, 0)
        total = len(members)
        rows.append(
            SourceConversionCalc(
                source_id=source_id,
                source_name=source_name,
                lead_count=total,
                by_status=dict(sorted(by_status.items())),
                converted_count=converted,
                conversion_rate=safe_rate(converted, total),
            )
        )
    return rows


@dataclass(frozen=True)
class WonLostReasonCalc:
    outcome: str  # "won" | "lost"
    reason_key: str
    display_reason: str
    deal_count: int
    total_amount: Decimal


def calc_won_lost_reasons(
    deals: Iterable[DealAmountInput],
    stages: Iterable[StageInput],
) -> list[WonLostReasonCalc]:
    stage_by_id = {s.stage_id: s for s in stages}
    # key -> (display, count, amount)
    buckets: dict[tuple[str, str], tuple[str, int, Decimal]] = {}

    for deal in deals:
        stage = stage_by_id.get(deal.stage_id)
        if stage is None:
            continue
        if stage.is_won:
            outcome = "won"
            raw = deal.won_reason
        elif stage.is_lost:
            outcome = "lost"
            raw = deal.lost_reason
        else:
            continue
        key = normalize_reason(raw) or "(none)"
        display = (raw or "").strip() or "(none)"
        existing = buckets.get((outcome, key))
        if existing is None:
            buckets[(outcome, key)] = (display, 1, deal.amount)
        else:
            disp, count, amount = existing
            buckets[(outcome, key)] = (disp, count + 1, amount + deal.amount)

    rows: list[WonLostReasonCalc] = []
    for (outcome, reason_key), (display, count, amount) in sorted(
        buckets.items(),
        key=lambda item: (item[0][0], -item[1][1], item[0][1]),
    ):
        rows.append(
            WonLostReasonCalc(
                outcome=outcome,
                reason_key=reason_key,
                display_reason=display,
                deal_count=count,
                total_amount=amount,
            )
        )
    return rows


def overall_lead_conversion_rate(
    leads: Iterable[LeadSourceInput],
    *,
    converted_status: str = "converted",
) -> float:
    items = list(leads)
    if not items:
        return 0.0
    converted = sum(1 for lead in items if lead.status == converted_status)
    return safe_rate(converted, len(items))
