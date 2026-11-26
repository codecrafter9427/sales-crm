# Sales CRM — MVP Specification

Portfolio MVP for Product 2 (Sales CRM). **Milestone 3** delivers AI lead brief, follow-up drafts, and the Next-best-action Inbox differentiator. Mobile polish remains backlog (M4).

## Purpose

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups — with a transparent **Next-best-action Inbox** differentiator.

## Roles

| Role | Access |
|------|--------|
| Admin | Settings, users, all organization data |
| Sales Manager | Pipeline, team reports, all sales records |
| Sales Rep | Assigned records and activities only |

Every business record is organization-scoped. Endpoints enforce tenant authorization server-side (JWT `org_id` claim + DB filter). Sales Rep list/get filters by owner/assignee where applicable.

## Entities

| Entity | Notes | Status |
|--------|--------|--------|
| Organization | Tenant root | Model + seed |
| User | Auth subject + role membership | Model + seed + JWT |
| Contact | Person linked to company | Full CRUD (org-scoped) |
| Company | Account / organization customer | Full CRUD (org-scoped) |
| Lead | Source, status, owner, tags, notes | Full CRUD + list/filter |
| Deal | Amount, currency, stage, probability, expected close | Full CRUD + stage updates |
| Pipeline | Named pipeline configuration | List/get + board totals |
| PipelineStage | New, Qualified, Proposal, Negotiation, Won, Lost | Seeded; board columns |
| Activity | Calls, meetings, emails logged, notes | Create + chronological timeline |
| Task | Due date, priority, completion, assignment | Full CRUD + today filter |
| Tag | Lead/contact labeling | Model + seed (M4 polish) |
| LeadSource | Capture attribution | Model + seed |
| AuditEvent | Approvals and important mutations | Stage-change audit events |

## API groups (`/api/v1`)

| Group | Status |
|-------|--------|
| `/auth/demo-login` | Demo JWT against seeded users |
| `/auth/me` | Current user + organization |
| `/contacts` | Org-scoped CRUD |
| `/companies` | Org-scoped CRUD |
| `/leads` | Org-scoped CRUD + status/search filters |
| `/deals` | Org-scoped CRUD |
| `/deals/{id}/stage` | Stage update; Won/Lost requires `confirm_won_lost` |
| `/pipelines` | List/get |
| `/pipelines/{id}/board` | Kanban columns + open/won/lost totals |
| `/activities` | Create + chronological list (timeline) |
| `/tasks` | CRUD + `/today` |
| `/reports/sales` | Coming Soon stub |
| `/ai/lead-brief` | Auth + authorized notes/activity summary via AIProvider |
| `/ai/follow-up-draft` | Auth + draft-only message (never auto-sent) |
| `/ai/next-actions` | Rules-first Inbox with explainable reasons |

Shared conventions: REST JSON, UUID PKs, UTC timestamps, decimal monetary values, error shape `{error:{code,message,details}}`, list pagination/search/sort/filters.

AI request baseline: `{input, context_ids, options}`  
AI response baseline: `{result, explanation, sources:[{type,id,label}], requires_confirmation}`

## Web (M3)

- Dashboard: open pipeline value, open tasks, won total, next-action count
- Contact/company directory with create forms and searchable list
- Lead capture with status filter + **lead brief** + **follow-up draft** (edit/copy)
- Deal create + pipeline Kanban stage updates (confirm Won/Lost)
- Activity timeline on contact (chronological); add note
- Tasks create/complete
- **Next-best-action Inbox** with reasons + create-task action

Deferred: duplicate merge UI, CSV import/export, saved views.

## Mobile baseline (planned — M4; can wait)

- Today’s tasks, overdue reminders, pipeline summary
- Contact/company profile; create/edit lead and deal
- Quick note, call outcome, meeting, follow-up task
- Deal pipeline and stage update
- Business card camera + free on-device OCR (review before save)
- Offline lead/note drafts with sync state
- In-app reminders without paid push

## AI features (M3)

| Feature | Behavior |
|---------|----------|
| Lead brief | Summarize authorized notes and recent activity |
| Follow-up assistant | Draft tailored message; user edits/copies; never auto-sends |
| Stale-deal assistant | Flag inactivity inside Next-best-action Inbox with proposed next step |
| Next-best-action Inbox | Prioritize overdue tasks, stale deals, leads without next step; show why; support task creation |

Rules: backend-only model calls; typed I/O; validate output; label AI content; human approval before business-changing actions; DemoAIProvider when Ollama unavailable.

## Differentiator — Next-best-action Inbox

Prioritized inbox combining:

1. Overdue tasks
2. Stale deals (no recent activity)
3. Leads without a scheduled next step

Each item must show an **explainable reason** and offer a **create task** action. Rules-first ranking with optional AI explanation; never auto-mutate records without confirmation.

## Acceptance criteria

| # | Criterion | Status |
|---|-----------|--------|
| 1 | Mobile-created lead appears on web | Not started (M4) |
| 2 | Stage changes update pipeline totals | **Met (M2)** |
| 3 | Activity timeline is chronological | **Met (M2)** |
| 4 | Duplicate suggestion can be reviewed/merged | Deferred (UI polish) |
| 5 | Follow-up is draft only (never auto-sent) | **Met (M3)** |
| 6 | Next-action item has explainable reason + task action | **Met (M3)** |
| 7 | Local setup: Docker Postgres + migrations + seed + health + demo login | **Met (M1)** |
| 8 | Org-scoped auth enforced server-side | **Met (M1–M3)** |
| 9 | No paid APIs required | **Met** |

## Seed targets

25 contacts, 10 companies, 15 leads, 12 deals across stages, 30 activities/tasks. Fictional data only. Demo org with Admin, Sales Manager, and Sales Rep. Isolation tenant for cross-org tests. Includes overdue tasks and backdated open deals for Inbox demos.

## Backlog by milestone

### Milestone 2 — Core CRM — **Done**

- Full CRUD for contacts, companies, leads, deals, activities, tasks
- Pipeline Kanban and Won/Lost confirmation
- Activity timeline (chronological)
- Sales Rep assignment scoping (owner/assignee filters)
- Web primary workflow end-to-end
- Deferred: duplicate detection review/merge UI polish, CSV

### Milestone 3 — AI + differentiator — **Done**

- AIProvider + DemoAIProvider + optional Ollama adapter (fallback when unreachable)
- Lead brief, follow-up draft (draft-only)
- Next-best-action Inbox with explainable reasons + create-task from item
- Web UI for brief, draft, and Inbox
- Tests for demo AI, prioritization reasons, and AI auth

### Milestone 4 — Polish + mobile

- Flutter OCR path, offline drafts, in-app reminders
- CSV import/export, saved views, sales reports
- Broader API/E2E tests, lint/type gates, demo recording
- Production-hardening notes (rate limits, audit completeness)

## Assumptions

- Single-product folder under `products/sales-crm/`; no cross-product coupling
- Free stack only; Ollama optional
- Vertical slice first when implementing features; backlog stays visible
- Mobile run can wait past M3
