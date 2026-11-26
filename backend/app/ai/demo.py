"""Deterministic DemoAIProvider — works without Ollama or network."""

from app.ai.base import AIProvider, AIRequest, AIResponse, AISource


class DemoAIProvider(AIProvider):
    async def lead_brief(self, request: AIRequest) -> AIResponse:
        lead_id = str(request.context_ids[0]) if request.context_ids else "demo-lead"
        return AIResponse(
            result={
                "summary": (
                    "Demo lead brief: prospect expressed interest in a service package. "
                    "Last touch was a discovery call; next step is a proposal review."
                ),
                "key_points": [
                    "Interest confirmed in discovery call",
                    "Budget not yet verified",
                    "Decision maker identified",
                ],
                "provider": "demo",
            },
            explanation="Deterministic demo summary based on stub context (no model call).",
            sources=[
                AISource(type="lead", id=lead_id, label="Demo lead"),
                AISource(type="activity", id="demo-activity-1", label="Discovery call"),
            ],
            requires_confirmation=False,
        )

    async def follow_up_draft(self, request: AIRequest) -> AIResponse:
        objective = request.input.get("objective", "check in")
        return AIResponse(
            result={
                "subject": "Following up on our conversation",
                "body": (
                    f"Hi — quick follow-up regarding {objective}. "
                    "Happy to share a short proposal or book a 15-minute call. "
                    "What works best for you?"
                ),
                "tone": "professional",
                "provider": "demo",
            },
            explanation="Draft-only message. User must edit/copy; never auto-sent.",
            sources=[
                AISource(type="lead", id="demo-lead", label="Demo lead context"),
            ],
            requires_confirmation=True,
        )

    async def next_actions(self, request: AIRequest) -> AIResponse:
        return AIResponse(
            result={
                "items": [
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
                ],
                "provider": "demo",
            },
            explanation=(
                "Next-best-action Inbox demo ranking: overdue tasks, stale deals, "
                "and leads without a next step. Reasons are rule-based stubs."
            ),
            sources=[
                AISource(type="inbox", id="next-actions", label="Next-best-action Inbox"),
            ],
            requires_confirmation=True,
        )
