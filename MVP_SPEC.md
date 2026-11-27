# Sales CRM — MVP Specification

Portfolio MVP for Product 2 (Sales CRM). **Milestone 5** delivers the Flutter mobile deal workflow: stage updates (with Won/Lost confirm), activity logging, and follow-up task creation against existing APIs — no web required for that path.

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
| Contact | Person linked to company | Full CRUD + duplicates/merge + CSV |
| Company | Account / organization customer | Full CRUD (org-scoped) |
| Lead | Source, status, owner, tags, notes | Full CRUD + CSV |
| Deal | Amount, currency, stage, probability, expected close | Full CRUD + stage updates |
| Pipeline | Named pipeline configuration | List/get + board totals |
| PipelineStage | New, Qualified, Proposal, Negotiation, Won, Lost | Seeded; board columns |
| Activity | Calls, meetings, emails logged, notes | Create + chronological timeline |
| Task | Due date, priority, completion, assignment | Full CRUD + today filter |
| Tag | Lead/contact labeling | Model + seed |
| LeadSource | Capture attribution | Model + seed |
| AuditEvent | Approvals and important mutations | Stage-change + merge audit events |

## API groups (`/api/v1`)

| Group | Status |
|-------|--------|
| `/auth/demo-login` | Demo JWT against seeded users |
| `/auth/me` | Current user + organization |
| `/contacts` | Org-scoped CRUD |
| `/contacts/duplicates` | Email/phone duplicate groups |
| `/contacts/merge` | Review merge — archive secondary, never hard-delete |
| `/contacts/export` · `/contacts/import` | CSV |
| `/companies` | Org-scoped CRUD |
| `/leads` | Org-scoped CRUD + status/search filters |
| `/leads/export` · `/leads/import` | CSV |
| `/deals` | Org-scoped CRUD |
| `/deals/{id}/stage` | Stage update; Won/Lost requires `confirm_won_lost` |
| `/pipelines` | List/get |
| `/pipelines/{id}/board` | Kanban columns + open/won/lost totals |
| `/activities` | Create + chronological list (timeline) |
| `/tasks` | CRUD + `/today` |
| `/reports/sales` | Stage conversion + pipeline by owner |
| `/ai/lead-brief` | Auth + authorized notes/activity summary via AIProvider |
| `/ai/follow-up-draft` | Auth + draft-only message (never auto-sent) |
| `/ai/next-actions` | Rules-first Inbox with explainable reasons |

Shared conventions: REST JSON, UUID PKs, UTC timestamps, decimal monetary values, error shape `{error:{code,message,details}}`, list pagination/search/sort/filters.

AI request baseline: `{input, context_ids, options}`  
AI response baseline: `{result, explanation, sources:[{type,id,label}], requires_confirmation}`

## Web (M4)

- Dashboard: open pipeline value, open tasks, won total, next-action count
- Contact/company directory with create forms, searchable list, CSV import/export
- Duplicate contacts page with explicit merge confirmation
- Lead capture with status filter, CSV, **lead brief** + **follow-up draft** (edit/copy)
- Deal create + pipeline Kanban stage updates (confirm Won/Lost)
- Activity timeline on contact (chronological); add note
- Tasks create/complete with loading/empty states
- Sales reports: stage conversion + pipeline by owner
- **Next-best-action Inbox** with reasons + create-task action
- Shared loading / error / empty messaging on major lists

Deferred / backlog: saved views, OCR, offline drafts, richer source/won-lost reason charts.

## Mobile (M5)

- Today’s open tasks from API (includes follow-ups created from deals)
- Interactive pipeline board: stage counts/totals + deals; tap deal → detail
- **Deal detail workflow (no web required):**
  - Change stage (`PATCH /deals/{id}/stage`); Won/Lost confirmation dialog
  - Record activity (`POST /activities` with `deal_id`)
  - Create follow-up task (`POST /tasks` with `deal_id`); visible on Today after tab refresh
- Create/list leads against shared API (appears on web)
- Demo login against seeded Admin
- Flutter SDK documented as required for device run; missing SDK does not block web/API demos

Still Coming Soon (M6 / backlog): business card OCR, offline drafts/sync, in-app reminders, contact/company profile edit.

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
| 1 | Mobile-created lead appears on web | **Met (M4)** when Flutter + API running |
| 2 | Stage changes update pipeline totals | **Met (M2)**; **mobile (M5)** reloads board after stage change |
| 3 | Activity timeline is chronological | **Met (M2)**; deal timeline on mobile **Met (M5)** |
| 4 | Duplicate suggestion can be reviewed/merged | **Met (M4)** |
| 5 | Follow-up is draft only (never auto-sent) | **Met (M3)** |
| 6 | Next-action item has explainable reason + task action | **Met (M3)** |
| 7 | Local setup: Docker Postgres + migrations + seed + health + demo login | **Met (M1)** |
| 8 | Org-scoped auth enforced server-side | **Met (M1–M5)** |
| 9 | No paid APIs required | **Met** |
| 10 | CSV import/export for contacts or leads | **Met (M4)** |
| 11 | Basic sales reports (stage / by owner) | **Met (M4)** |
| 12 | Mobile deal stage + activity + follow-up without web | **Met (M5)** when Flutter + API running |

## Seed targets

25 contacts (+ intentional duplicate email/phone pairs), 10 companies, 15 leads, 12 deals across stages, 30 activities/tasks. Fictional data only. Demo org with Admin, Sales Manager, and Sales Rep. Isolation tenant for cross-org tests. Includes overdue tasks and backdated open deals for Inbox demos.

## Backlog by milestone

### Milestone 2 — Core CRM — **Done**

### Milestone 3 — AI + differentiator — **Done**

### Milestone 4 — Polish + mobile shell — **Done**

### Milestone 5 — Mobile deal workflow — **Done**

- Flutter Pipeline → deal detail: stage picker, Won/Lost confirm, activity form, follow-up task
- ApiClient: deals/stage, activities, tasks
- Board/Today refresh after mutations; widget tests + backend M5 contract test
- Docs/DEMO updated; OCR/offline/reminders still Coming Soon

### Remaining backlog (post-M5)

- Saved views
- Business card OCR + offline drafts + in-app reminders
- Broader source conversion / won-lost reason analytics UI
- Production-hardening (rate limits, richer audit)

## Assumptions

- Single-product folder under `products/sales-crm/`; no cross-product coupling
- Free stack only; Ollama optional
- Flutter missing must not block web/API milestone acceptance
- M5 adds no DB migration — reuses existing deal/activity/task APIs
