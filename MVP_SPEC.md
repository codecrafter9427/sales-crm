# Sales CRM — MVP Specification

Portfolio MVP for Product 2 (Sales CRM). **Milestone 1** delivers database, auth, seed, and health. Full CRM workflows remain backlog.

## Purpose

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups — with a transparent **Next-best-action Inbox** differentiator.

## Roles

| Role | Access |
|------|--------|
| Admin | Settings, users, all organization data |
| Sales Manager | Pipeline, team reports, all sales records |
| Sales Rep | Assigned records and activities only |

Every business record is organization-scoped. Endpoints enforce tenant authorization server-side (JWT `org_id` claim + DB filter). Role-based assignment filters for Sales Reps land in M2.

## Entities

| Entity | Notes | M1 |
|--------|--------|----|
| Organization | Tenant root | Model + seed |
| User | Auth subject + role membership | Model + seed + JWT |
| Contact | Person linked to company | Model + seed + org-scoped list/get |
| Company | Account / organization customer | Model + seed |
| Lead | Source, status, owner, tags, notes | Model + seed |
| Deal | Amount, currency, stage, probability, expected close | Model + seed |
| Pipeline | Named pipeline configuration | Model + seed |
| PipelineStage | New, Qualified, Proposal, Negotiation, Won, Lost | Model + seed |
| Activity | Calls, meetings, emails logged, notes | Model + seed |
| Task | Due date, priority, completion, assignment | Model + seed |
| Tag | Lead/contact labeling | Model + seed |
| LeadSource | Capture attribution | Model + seed |
| AuditEvent | Approvals and important mutations | Model + seed event |

## API groups (`/api/v1`)

| Group | Status |
|-------|--------|
| `/auth/demo-login` | Demo JWT against seeded users |
| `/auth/me` | Current user + organization |
| `/contacts` | Org-scoped GET list/get (M1); mutations Coming Soon |
| `/companies` | Coming Soon stub |
| `/leads` | Coming Soon stub |
| `/deals` | Coming Soon stub |
| `/pipelines` | Coming Soon stub |
| `/activities` | Coming Soon stub |
| `/tasks` | Coming Soon stub |
| `/reports/sales` | Coming Soon stub |
| `/ai/lead-brief` | Stub via AIProvider |
| `/ai/follow-up-draft` | Stub via AIProvider |
| `/ai/next-actions` | Stub via AIProvider (differentiator) |

Shared conventions: REST JSON, UUID PKs, UTC timestamps, decimal monetary values, error shape `{error:{code,message,details}}`, list pagination/search/sort/filters.

AI request baseline: `{input, context_ids, options}`  
AI response baseline: `{result, explanation, sources:[{type,id,label}], requires_confirmation}`

## Web baseline (planned — M2+)

- Dashboard: leads by stage, open pipeline value, overdue follow-ups, won/lost this month
- Contact/company directory and searchable profiles
- Lead capture and deal management
- Configurable pipeline + Kanban stage updates (confirm Won/Lost)
- Activity timeline; tasks/reminders
- Duplicate detection (review/merge, never auto-delete)
- Search, filters, saved views, CSV import/export
- Reports: conversion, sources, won/lost reasons, pipeline by owner, overdue tasks
- Email activity logging only (no paid email sending)

## Mobile baseline (planned — M4; can wait)

- Today’s tasks, overdue reminders, pipeline summary
- Contact/company profile; create/edit lead and deal
- Quick note, call outcome, meeting, follow-up task
- Deal pipeline and stage update
- Business card camera + free on-device OCR (review before save)
- Offline lead/note drafts with sync state
- In-app reminders without paid push

## AI features (planned — M3)

| Feature | Behavior |
|---------|----------|
| Lead brief | Summarize authorized notes and recent activity |
| Follow-up assistant | Draft tailored message; user edits/copies; never auto-sends |
| Stale-deal assistant | Flag inactivity; propose next step |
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
| 1 | Mobile-created lead appears on web | Not started (M2/M4) |
| 2 | Stage changes update pipeline totals | Not started (M2) |
| 3 | Activity timeline is chronological | Not started (M2) |
| 4 | Duplicate suggestion can be reviewed/merged | Not started (M2) |
| 5 | Follow-up is draft only (never auto-sent) | Stub only (M3) |
| 6 | Next-action item has explainable reason + task action | Stub only (M3) |
| 7 | Local setup: Docker Postgres + migrations + seed + health + demo login | **Met (M1)** |
| 8 | Org-scoped auth enforced server-side | **Met (M1)** |
| 9 | No paid APIs required | **Met** |

## Seed targets (M1)

25 contacts, 10 companies, 15 leads, 12 deals across stages, 30 activities/tasks. Fictional data only. Demo org with Admin, Sales Manager, and Sales Rep. Isolation tenant for cross-org tests.

## Backlog by milestone

### Milestone 2 — Core CRM

- Full CRUD for contacts, companies, leads, deals, activities, tasks
- Pipeline Kanban and Won/Lost confirmation
- Activity timeline (chronological)
- Duplicate detection review/merge (never auto-delete)
- Sales Rep assignment scoping
- Web primary workflow end-to-end

### Milestone 3 — AI + differentiator

- Ollama live inference wiring behind AIProvider
- Lead brief, follow-up draft, stale-deal assistant
- Next-best-action Inbox with explainable reasons

### Milestone 4 — Polish + mobile

- Flutter OCR path, offline drafts, in-app reminders
- CSV import/export, saved views, sales reports
- Broader API/E2E tests, lint/type gates, demo recording
- Production-hardening notes (rate limits, audit completeness)

## Assumptions

- Single-product folder under `products/sales-crm/`; no cross-product coupling
- Free stack only; Ollama optional
- Vertical slice first when implementing features; backlog stays visible
- Mobile run can wait past M1
