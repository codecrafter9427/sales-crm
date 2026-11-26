# Sales CRM — MVP Specification

Portfolio MVP for Product 2 (Sales CRM). This document tracks intended scope; the current codebase is a **skeleton only**.

## Purpose

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups — with a transparent **Next-best-action Inbox** differentiator.

## Roles

| Role | Access |
|------|--------|
| Admin | Settings, users, all organization data |
| Sales Manager | Pipeline, team reports, all sales records |
| Sales Rep | Assigned records and activities only |

Every business record is organization-scoped. Endpoints must enforce tenant authorization server-side (not yet implemented).

## Entities

| Entity | Notes |
|--------|--------|
| Organization | Tenant root |
| User | Auth subject + role membership |
| Contact | Person linked to company |
| Company | Account / organization customer |
| Lead | Source, status, owner, tags, notes |
| Deal | Amount, currency, stage, probability, expected close |
| Pipeline | Named pipeline configuration |
| PipelineStage | Default: New, Qualified, Proposal, Negotiation, Won, Lost |
| Activity | Calls, meetings, emails logged, notes |
| Task | Due date, priority, completion, assignment |
| Tag | Lead/contact labeling |
| LeadSource | Capture attribution |
| AuditEvent | Approvals and important mutations |

## API groups (`/api/v1`)

| Group | Status |
|-------|--------|
| `/auth` | Demo login placeholder |
| `/contacts` | Coming Soon stub |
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

## Web baseline (planned)

- Dashboard: leads by stage, open pipeline value, overdue follow-ups, won/lost this month
- Contact/company directory and searchable profiles
- Lead capture and deal management
- Configurable pipeline + Kanban stage updates (confirm Won/Lost)
- Activity timeline; tasks/reminders
- Duplicate detection (review/merge, never auto-delete)
- Search, filters, saved views, CSV import/export
- Reports: conversion, sources, won/lost reasons, pipeline by owner, overdue tasks
- Email activity logging only (no paid email sending)

## Mobile baseline (planned)

- Today’s tasks, overdue reminders, pipeline summary
- Contact/company profile; create/edit lead and deal
- Quick note, call outcome, meeting, follow-up task
- Deal pipeline and stage update
- Business card camera + free on-device OCR (review before save)
- Offline lead/note drafts with sync state
- In-app reminders without paid push

## AI features (planned)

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

## Acceptance criteria (Milestone targets)

| # | Criterion | Status |
|---|-----------|--------|
| 1 | Mobile-created lead appears on web | Not started |
| 2 | Stage changes update pipeline totals | Not started |
| 3 | Activity timeline is chronological | Not started |
| 4 | Duplicate suggestion can be reviewed/merged | Not started |
| 5 | Follow-up is draft only (never auto-sent) | Stub only |
| 6 | Next-action item has explainable reason + task action | Stub only |
| 7 | Local setup: Docker Postgres + health + demo login shell | Skeleton |
| 8 | No paid APIs required | Met |

## Seed targets (later)

25 contacts, 10 companies, 15 leads, 12 deals across stages, 30 activities/tasks. Fictional data only. Demo org with at least two roles.

## Backlog (explicitly deferred)

- Full SQLAlchemy models + Alembic migrations + seed script
- Real JWT/session auth and RBAC
- Contacts/companies/leads/deals/tasks CRUD
- Pipeline Kanban and Won/Lost confirmation
- Activity timeline and duplicate merge UX
- CSV import/export and saved views
- Sales reports
- Ollama live inference wiring
- Flutter OCR, offline queue, in-app reminders
- Tenant authorization tests, unit/API/E2E tests
- Production hardening (rate limits, audit completeness)

## Assumptions

- Single-product folder under `products/sales-crm/`; no cross-product coupling
- Free stack only; Ollama optional
- Vertical slice first when implementing features; backlog stays visible
