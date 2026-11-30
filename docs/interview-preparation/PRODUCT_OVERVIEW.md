# Sales CRM — Product Overview

**Repo:** `products/sales-crm/`  
**Version:** `0.7.0-m7`  
**Status:** Milestone 7 complete (authz/audit/ops hardening). **Not** security-certified or GA.

## One-liner

Lightweight multi-tenant CRM for small service / B2B teams: contacts, companies, leads, deals, pipeline, activities/tasks, Next-best-action Inbox, duplicates/merge, reports, Insights connector, Flutter deal workflow — all on a free local stack.

## Who it is for

- Small field/service businesses and B2B sales teams needing pipeline + follow-ups without enterprise CRM weight.
- Portfolio / pilot demos with Docker Postgres, FastAPI, Next.js, optional Flutter.

## Differentiator

**Next-best-action Inbox** (`POST /api/v1/ai/next-actions`): rules-first ranking of overdue tasks, stale open deals (default 14 days), and leads without an open task — each item carries an **explainable reason** and suggests `create_task` (mutation only via `POST /tasks`).

## Roles (enforced server-side)

| Role | Seed email | Access (code) |
|------|------------|---------------|
| Admin | `demo@salescrm.local` | Full org data; mint/revoke connector keys |
| Sales Manager | `manager@salescrm.local` | Team pipeline/reports; Insights JWT fallback |
| Sales Rep | `rep@salescrm.local` | Own leads/deals/contacts (list + mutate); assignee/created tasks |
| Isolation Admin | `other@salescrm.local` | Separate tenant for cross-org tests |

Passwords: `demo` when `ALLOW_DEMO_LOGIN=true` (exempt from min-length policy).

## Surfaces

| Surface | Port / notes | Key routes |
|---------|--------------|------------|
| Web (Next.js 14) | `3002` | Dashboard, Inbox, Contacts, Duplicates, Leads, Deals, Pipeline, Tasks, Reports, Audit |
| API (FastAPI) | `8002`, prefix `/api/v1` | Auth, CRM CRUD, AI, reports, saved views, audit, Insights connector |
| Postgres | Host `5433` → container `5432` | UUID PKs, Alembic migrations |
| Flutter mobile | Emulator / device | Today, Pipeline (+ deal detail), Leads |

## Milestone map (done)

| # | Focus |
|---|--------|
| M1 | Env, Docker Postgres, models, Alembic, demo JWT, org scoping, seed, health |
| M2 | Core CRM CRUD, Kanban + Won/Lost, activities/tasks |
| M3 | AIProvider, lead brief, follow-up draft, Next-best-action Inbox |
| M4 | Duplicates/merge, CSV, sales reports, Flutter shell |
| M5 | Flutter deal stage / activity / follow-up |
| M6 | Saved views, source/won-lost reports + charts/CSV, Insights connector, hardening |
| M7 | Sales Rep ownership on mutations, audit API + web Audit page, structured logs, deploy/data-protection docs, CI + Flutter test job |

## What is intentionally NOT shipped

- Business card OCR, offline drafts, in-app reminders (Coming Soon on mobile).
- Contact/company profile edit on mobile.
- Full identity: invite, email verification, password reset, MFA.
- Paid LLM / email sending — default `AI_PROVIDER=demo`; optional local Ollama.
- Shared-DB coupling with Business Insights (HTTP connector only).
- Hard-delete of contacts/leads/deals (archive preferred).

## Seed targets (fictional)

~25 contacts (incl. intentional duplicate pairs), 10 companies, 15 leads, 12 deals across stages, ~30 activities/tasks, varied won/lost reasons, sample saved view — via `python -m scripts.seed` (clears only `acme-services` / `other-tenant` slugs).

## Honest positioning for interviews

This is a **portfolio MVP with production-readiness hardening**, suitable for controlled pilots with documented auth provisioning — not a claim of enterprise security or general availability. See `docs/AUTH_PROVISIONING.md` and `docs/DEPLOY.md`.
