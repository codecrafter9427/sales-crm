# Sales CRM — MVP Specification

Portfolio MVP for Product 2 (Sales CRM). **Milestone 7** hardens production readiness: Sales Rep ownership on mutations, lead/deal audit history, ops docs, CI. M6 delivered saved views, source/won-lost reports, Insights connector. Not security-certified or GA.

## Purpose

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups — with a transparent **Next-best-action Inbox** differentiator.

## Roles

| Role | Access |
|------|--------|
| Admin | Settings, users, all organization data, connector key mint/revoke |
| Sales Manager | Pipeline, team reports, all sales records, Insights JWT fallback |
| Sales Rep | Assigned records and activities only (scoped reports) |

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
| SavedView | Named filter presets per user/entity | M6 CRUD |
| ConnectorApiKey | Hashed Insights connector secrets | M6 Admin mint/revoke |
| AuditEvent | Important mutations | Stage-change, lead/deal update/archive, merge, saved views, connector keys; `GET /audit` |

## API groups (`/api/v1`)

| Group | Status |
|-------|--------|
| `/auth/demo-login` | Demo JWT; rate-limited; password min-length (demo password exempt) |
| `/auth/refresh` | Re-issue access JWT from valid non-expired token |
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
| `/reports/sales` | Stage + by owner + source conversion + won/lost reasons |
| `/reports/source-conversion` | Lead conversion by source |
| `/reports/won-lost-reasons` | Aggregated close reasons |
| `/reports/sales/export.csv` | CSV slices: stage \| owner \| source \| won_lost |
| `/saved-views` | CRUD filter presets (owner-scoped) |
| `/settings/connector-keys` | Admin mint/list/revoke Insights keys |
| `/audit` | Org-scoped audit history (read) |
| `/connectors/insights/v1/*` | Read-only Insights contract |
| `/ai/lead-brief` | Auth + authorized notes/activity summary via AIProvider |
| `/ai/follow-up-draft` | Auth + draft-only message (never auto-sent) |
| `/ai/next-actions` | Rules-first Inbox with explainable reasons |

Shared conventions: REST JSON, UUID PKs, UTC timestamps, decimal monetary values, error shape `{error:{code,message,details}}`, list pagination/search/sort/filters.

## Web (M6)

- Prior M4 surfaces retained (dashboard, directory, duplicates, pipeline, Inbox, tasks)
- **Reports:** stage share ring + source conversion bars + won/lost reason bars + CSV export
- **Leads / Deals:** save, apply, delete filter views
- Shared loading / error / empty messaging on major lists

Deferred / backlog: Flutter OCR, offline drafts, in-app reminders, contact/company profile edit on mobile.

## Mobile (M5 preserved)

- Deal detail workflow (stage, activity, follow-up) unchanged in M6
- OCR / offline / reminders still Coming Soon

## AI features (M3)

| Feature | Behavior |
|---------|----------|
| Lead brief | Summarize authorized notes and recent activity |
| Follow-up assistant | Draft tailored message; user edits/copies; never auto-sends |
| Stale-deal assistant | Flag inactivity inside Next-best-action Inbox with proposed next step |
| Next-best-action Inbox | Prioritize overdue tasks, stale deals, leads without next step; show why; support task creation |

## Differentiator — Next-best-action Inbox

Prioritized inbox combining overdue tasks, stale deals, and leads without a next step. Each item shows an **explainable reason** and a **create task** action.

## Acceptance criteria

| # | Criterion | Status |
|---|-----------|--------|
| 1 | Mobile-created lead appears on web | **Met (M4)** when Flutter + API running |
| 2 | Stage changes update pipeline totals | **Met (M2)**; **mobile (M5)** |
| 3 | Activity timeline is chronological | **Met (M2/M5)** |
| 4 | Duplicate suggestion can be reviewed/merged | **Met (M4)** |
| 5 | Follow-up is draft only (never auto-sent) | **Met (M3)** |
| 6 | Next-action item has explainable reason + task action | **Met (M3)** |
| 7 | Local setup: Docker Postgres + migrations + seed + health + demo login | **Met (M1)** |
| 8 | Org-scoped auth enforced server-side | **Met (M1–M6)** |
| 9 | No paid APIs required | **Met** |
| 10 | CSV import/export for contacts or leads | **Met (M4)** |
| 11 | Basic sales reports (stage / by owner) | **Met (M4)** |
| 12 | Mobile deal stage + activity + follow-up without web | **Met (M5)** |
| 13 | Saved views for leads/deals | **Met (M6)** |
| 14 | Source conversion + won/lost reason reports + charts/CSV | **Met (M6)** |
| 15 | Insights read-only connector + auth documented | **Met (M6)** |

## Seed targets

25 contacts (+ intentional duplicate email/phone pairs), 10 companies, 15 leads, 12 deals across stages, 30 activities/tasks. Varied won/lost reasons and sample saved views. Fictional data only.

## Backlog by milestone

### Milestone 2–5 — **Done**

### Milestone 6 — Integration & readiness — **Done**

- Saved views migration + CRUD + web apply
- Source conversion + won/lost reason reports; `report_calcs`; charts; CSV
- Hardening: password min length (demo exempt), login rate limit, refresh, audit, BACKUP.md, CI, env production guards, `/health/ready`
- Insights connector under `/api/v1/connectors/insights/v1/`

### Milestone 7 — Production readiness — **Done (hardening)**

- Sales Rep ownership on lead/deal/contact PATCH/stage/archive; hardened deal/lead lookups for activities
- Audit lead/deal updates + archive; audit list API + web Audit page
- Auth provisioning + deploy/data-protection docs; structured logs + correlation ID
- Standalone CI paths; Flutter INTERNET/applicationId/signing placeholders

### Remaining backlog (post-M7)

- Business card OCR + offline drafts + in-app reminders
- Contact/company mobile profile edit
- Multi-worker distributed rate limiting / revocable refresh tokens
- Full identity (invite, reset, MFA) — out of M7 scope

## Assumptions

- Single-product folder under `products/sales-crm/`; no cross-product DB coupling
- Free stack only; Ollama optional
- Flutter missing must not block web/API milestone acceptance
- Insights consumes HTTP only; source conversion is lead-centric (deals have no `lead_id`)
