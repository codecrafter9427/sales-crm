# Sales CRM — AI Implementation

AI is a **swappable provider** behind typed contracts. Default path needs **no paid APIs and no Ollama**. Follow-ups are **never auto-sent**.

## Provider interface

`backend/app/ai/base.py`

| Type | Fields / methods |
|------|------------------|
| `AIRequest` | `input`, `context_ids`, `options` |
| `AIResponse` | `result`, `explanation`, `sources[]`, `requires_confirmation` |
| `AISource` | `type`, `id`, `label` |
| `AIProvider` | abstract `lead_brief`, `follow_up_draft`, `next_actions` |

Registry: `backend/app/ai/__init__.py` → `get_ai_provider()`

| `AI_PROVIDER` | Class |
|---------------|--------|
| `demo` (default) | `DemoAIProvider` |
| `ollama` | `OllamaAIProvider` (falls back to demo) |

Config: `Settings.ai_provider`, `ollama_base_url` (`http://localhost:11434`), `ollama_model` (`llama3.2`).

## HTTP endpoints

`backend/app/api/v1/ai.py` — all require `get_current_user`.

### `POST /api/v1/ai/lead-brief`

1. Resolve `lead_id` from `input.lead_id` or `context_ids[0]`.  
2. `get_org_lead` (+ Sales Rep visibility check).  
3. Load up to 12 recent lead activities → `context`.  
4. Call `provider.lead_brief`.  
5. Return labeled summary + `key_points` + sources.

### `POST /api/v1/ai/follow-up-draft`

Same authz/context enrichment, then:

- Force `requires_confirmation = True`  
- Force `result["auto_sent"] = False`  
- Append “Never auto-sent.” to explanation if missing  

No email transport exists in the codebase.

### `POST /api/v1/ai/next-actions`

1. Run **rules engine** `build_next_actions` in `ai/inbox.py` (DB).  
2. Pass items into provider for wrapping/explanation.  
3. **Overwrite** `response.result["items"]` with the rules-built list (provider cannot invent ranking).  
4. Add `generated_at`.

Creating a task is a separate `POST /api/v1/tasks` — Inbox never mutates CRM rows.

## Rules-first Inbox (`ai/inbox.py`)

```mermaid
flowchart TB
  A[build_next_actions] --> B[collect_overdue_tasks]
  A --> C[collect_stale_deals]
  A --> D[collect_leads_without_next_step]
  B --> E[prioritize_items]
  C --> E
  D --> E
  E --> F["kind order: overdue → stale → lead_no_next_step\nthen priority, score, title"]
```

| Kind | Rule |
|------|------|
| `overdue_task` | Open task, `due_at < now`; Rep filter assignee/created_by |
| `stale_deal` | Open (not won/lost), last activity or `updated_at` older than `stale_days` (default **14**) |
| `lead_no_next_step` | Non-archived lead not disqualified/converted, no open task on lead |

Each item: `id`, `kind`, `title`, `priority`, **`reason`**, `suggested_action=create_task`, optional entity IDs, `score`.

Reason helpers are pure and unit-tested (`test_ai_m3.py`).

## DemoAIProvider

`backend/app/ai/demo.py` — deterministic:

- Lead brief uses authorized notes/activities when present; otherwise stub copy.  
- Follow-up builds a template body from objective/tone/contact; `auto_sent: false`.  
- Next actions prefers API-supplied `items`; stub list only if empty.

No network calls.

## OllamaAIProvider

`backend/app/ai/ollama.py`:

1. Ping `GET {base}/api/tags` (2s timeout).  
2. On failure → Demo fallback; mark `provider: demo-fallback`.  
3. Else `POST /api/generate` with `format: json` (12s).  
4. Invalid JSON → demo content with `ollama-fallback`.  
5. Follow-up always keeps `auto_sent: false`.  
6. `next_actions` stays rules-first; Ollama only labels availability in explanation.

## Web integration

`web/src/lib/api.ts`: `getLeadBrief`, `getFollowUpDraft`, `getNextActions`.  
Inbox page: `web/src/app/(app)/inbox/page.tsx` — shows **Why** reasons; create task action.  
Leads page: brief + draft message UI (copy/edit; not send).

## Security / privacy properties

- Only authorized lead context is passed to providers (org + ownership).  
- Sources list cites lead/activity IDs used.  
- No automatic CRM writes from AI endpoints.  
- Demo provider is interview-safe: explainable, offline, free.

## Limitations

| Claim to avoid | Reality |
|----------------|---------|
| “We use GPT-4” | Default is deterministic demo; Ollama optional/local |
| “AI ranks the inbox” | Ranking is SQL/rules; provider wraps |
| “AI emails customers” | Draft only |
| “Always-on LLM” | Ollama may be down; fallback is intentional |
