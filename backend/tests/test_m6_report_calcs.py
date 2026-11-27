"""Unit tests for deterministic report_calcs (no DB)."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from app.services.report_calcs import (
    DealAmountInput,
    LeadSourceInput,
    StageInput,
    calc_source_conversion,
    calc_stage_conversion,
    calc_won_lost_reasons,
    normalize_reason,
    overall_lead_conversion_rate,
    safe_rate,
)


def test_safe_rate_zero_safe() -> None:
    assert safe_rate(0, 0) == 0.0
    assert safe_rate(1, 0) == 0.0
    assert safe_rate(1, 4) == 0.25


def test_normalize_reason() -> None:
    assert normalize_reason(" Budget Cut ") == "budget cut"
    assert normalize_reason(None) == ""


def test_stage_conversion_and_totals() -> None:
    open_id, won_id, lost_id = uuid4(), uuid4(), uuid4()
    stages = [
        StageInput(open_id, "New", 0, False, False),
        StageInput(won_id, "Won", 1, True, False),
        StageInput(lost_id, "Lost", 2, False, True),
    ]
    deals = [
        DealAmountInput(open_id, Decimal("100")),
        DealAmountInput(open_id, Decimal("50")),
        DealAmountInput(won_id, Decimal("200")),
        DealAmountInput(lost_id, Decimal("25")),
    ]
    rows, totals = calc_stage_conversion(stages, deals)
    assert len(rows) == 3
    assert rows[0].deal_count == 2
    assert rows[0].share_of_pipeline == 0.5
    assert totals.open_pipeline_value == Decimal("150")
    assert totals.won_total == Decimal("200")
    assert totals.lost_total == Decimal("25")
    assert totals.open_deal_count == 2
    assert totals.won_deal_count == 1
    assert totals.lost_deal_count == 1


def test_source_conversion() -> None:
    src_a, src_b = uuid4(), uuid4()
    leads = [
        LeadSourceInput(uuid4(), src_a, "Website", "new"),
        LeadSourceInput(uuid4(), src_a, "Website", "converted"),
        LeadSourceInput(uuid4(), src_b, "Referral", "converted"),
        LeadSourceInput(uuid4(), None, None, "new"),
    ]
    rows = calc_source_conversion(leads)
    by_name = {r.source_name: r for r in rows}
    assert by_name["Website"].lead_count == 2
    assert by_name["Website"].converted_count == 1
    assert by_name["Website"].conversion_rate == 0.5
    assert by_name["Referral"].conversion_rate == 1.0
    assert by_name["Unspecified"].lead_count == 1
    assert overall_lead_conversion_rate(leads) == 0.5


def test_won_lost_reason_grouping_casefold() -> None:
    won_id, lost_id = uuid4(), uuid4()
    stages = [
        StageInput(won_id, "Won", 0, True, False),
        StageInput(lost_id, "Lost", 1, False, True),
    ]
    deals = [
        DealAmountInput(won_id, Decimal("10"), won_reason="Closed after demo"),
        DealAmountInput(won_id, Decimal("20"), won_reason=" CLOSED AFTER DEMO "),
        DealAmountInput(lost_id, Decimal("5"), lost_reason="Budget cut"),
        DealAmountInput(lost_id, Decimal("7"), lost_reason="budget cut"),
    ]
    rows = calc_won_lost_reasons(deals, stages)
    won = [r for r in rows if r.outcome == "won"]
    lost = [r for r in rows if r.outcome == "lost"]
    assert len(won) == 1
    assert won[0].deal_count == 2
    assert won[0].total_amount == Decimal("30")
    assert len(lost) == 1
    assert lost[0].deal_count == 2
    assert lost[0].total_amount == Decimal("12")
