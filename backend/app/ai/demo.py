"""Deterministic DemoAIProvider — works without Ollama or network."""

from __future__ import annotations

from typing import Any

from app.ai.base import AIProvider, AIRequest, AIResponse, AISource


def _activity_snippets(context: dict[str, Any], limit: int = 5) -> list[str]:
    activities = context.get("activities") or []
    snippets: list[str] = []
    for row in activities[:limit]:
        if not isinstance(row, dict):
            continue
        kind = row.get("activity_type") or "note"
        subject = row.get("subject") or "activity"
        body = (row.get("body") or "").strip()
        if body:
            snippets.append(f"{kind}: {subject} — {body[:120]}")
        else:
            snippets.append(f"{kind}: {subject}")
    return snippets


class DemoAIProvider(AIProvider):
    """Fixed, explainable stub responses; uses authorized context when provided."""

    async def lead_brief(self, request: AIRequest) -> AIResponse:
        context = request.input.get("context") or {}
        lead = context.get("lead") or {}
        lead_id = (
            str(lead.get("id"))
            if lead.get("id")
            else (str(request.context_ids[0]) if request.context_ids else "demo-lead")
        )
        title = lead.get("title") or "Demo lead"
        notes = (lead.get("notes") or "").strip()
        snippets = _activity_snippets(context)

        key_points: list[str] = []
        if notes:
            key_points.append(f"Lead notes: {notes[:160]}")
        key_points.extend(snippets[:3])
        if not key_points:
            key_points = [
                "Interest confirmed in discovery call",
                "Budget not yet verified",
                "Decision maker identified",
            ]

        if notes or snippets:
            summary = (
                f"Brief for \"{title}\": "
                + (f"notes highlight \"{notes[:100]}\". " if notes else "")
                + (
                    f"Recent activity includes {len(snippets)} authorized entries "
                    f"(latest: {snippets[0]})."
                    if snippets
                    else "No recent activities on file."
                )
            )
            explanation = (
                "Deterministic demo summary built only from authorized lead notes "
                "and activity the caller can access (no model call)."
            )
        else:
            summary = (
                "Demo lead brief: prospect expressed interest in a service package. "
                "Last touch was a discovery call; next step is a proposal review."
            )
            explanation = (
                "Deterministic demo summary based on stub context (no model call)."
            )

        sources = [AISource(type="lead", id=lead_id, label=title)]
        for row in (context.get("activities") or [])[:3]:
            if isinstance(row, dict) and row.get("id"):
                sources.append(
                    AISource(
                        type="activity",
                        id=str(row["id"]),
                        label=str(row.get("subject") or "Activity"),
                    )
                )

        return AIResponse(
            result={
                "summary": summary,
                "key_points": key_points,
                "provider": "demo",
                "lead_id": lead_id,
            },
            explanation=explanation,
            sources=sources,
            requires_confirmation=False,
        )

    async def follow_up_draft(self, request: AIRequest) -> AIResponse:
        context = request.input.get("context") or {}
        lead = context.get("lead") or {}
        objective = request.input.get("objective") or "check in"
        tone = request.input.get("tone") or "professional"
        contact_name = request.input.get("contact_name") or lead.get("contact_name") or "there"
        title = lead.get("title") or "our conversation"
        lead_id = (
            str(lead.get("id"))
            if lead.get("id")
            else (str(request.context_ids[0]) if request.context_ids else "demo-lead")
        )
        notes = (lead.get("notes") or "").strip()
        note_clause = f" Reflecting on: {notes[:100]}." if notes else ""

        body = (
            f"Hi {contact_name} — quick follow-up regarding {objective} "
            f"on \"{title}\".{note_clause} "
            "Happy to share a short proposal or book a 15-minute call. "
            "What works best for you?"
        )

        return AIResponse(
            result={
                "subject": f"Following up: {objective}",
                "body": body,
                "tone": tone,
                "provider": "demo",
                "lead_id": lead_id,
                "auto_sent": False,
            },
            explanation=(
                "Draft-only message labeled as AI-generated. "
                "User must edit/copy; never auto-sent."
            ),
            sources=[
                AISource(type="lead", id=lead_id, label=str(title)),
            ],
            requires_confirmation=True,
        )

    async def next_actions(self, request: AIRequest) -> AIResponse:
        # Prefer rules-engine items passed by the API; fall back to demo stubs.
        provided = request.input.get("items")
        if isinstance(provided, list) and provided:
            items = provided
            explanation = (
                "Next-best-action Inbox ranked by rules: overdue tasks first, "
                "then stale deals, then leads without a next step. "
                "Each reason is explainable; creating a task requires confirmation."
            )
        else:
            items = [
                {
                    "id": "nba-1",
                    "kind": "overdue_task",
                    "title": "Call Acme decision maker",
                    "priority": "high",
                    "reason": "Task due date was yesterday and remains incomplete.",
                    "suggested_action": "create_task",
                },
                {
                    "id": "nba-2",
                    "kind": "stale_deal",
                    "title": "Website redesign — Proposal",
                    "priority": "medium",
                    "reason": "No activity logged in 14+ days while deal is open.",
                    "suggested_action": "create_task",
                },
                {
                    "id": "nba-3",
                    "kind": "lead_no_next_step",
                    "title": "Inbound: Northwind Consulting",
                    "priority": "medium",
                    "reason": "Lead has no open task or scheduled follow-up.",
                    "suggested_action": "create_task",
                },
            ]
            explanation = (
                "Next-best-action Inbox demo ranking: overdue tasks, stale deals, "
                "and leads without a next step. Reasons are rule-based stubs."
            )

        return AIResponse(
            result={
                "items": items,
                "provider": "demo",
            },
            explanation=explanation,
            sources=[
                AISource(
                    type="inbox",
                    id="next-actions",
                    label="Next-best-action Inbox",
                ),
            ],
            requires_confirmation=True,
        )
