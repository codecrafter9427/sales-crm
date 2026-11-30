# Sales CRM — Interview Preparation Plan (Phase 1)

**Product:** `products/sales-crm/`  
**Version:** `0.7.0-m7` (`backend/app/core/version.py`)  
**Scope:** Technical knowledge extraction only — no UI modernization, no commits.

## Objective

Produce code-grounded Markdown under `docs/interview-preparation/` so an engineer can walk through architecture, request paths, Flutter mobile, AI/Inbox, authz/audit, testing, and tradeoffs without inventing features.

## Source inventory (inspected)

| Area | Paths |
|------|--------|
| Product docs | `README.md`, `MVP_SPEC.md`, `DEMO.md`, `docs/DEPLOY.md`, `docs/AUTH_PROVISIONING.md`, `docs/BACKUP.md`, `docs/DATA_PROTECTION.md` |
| Backend entry | `backend/app/main.py`, `backend/app/api/v1/__init__.py` |
| Auth / deps | `backend/app/api/v1/auth.py`, `backend/app/core/deps.py`, `backend/app/core/security.py`, `backend/app/core/config.py` |
| Domain models | `backend/app/models/crm.py`, `organization.py`, `enums.py`, `base.py` |
| CRM APIs | `contacts`, `companies`, `leads`, `deals`, `pipelines`, `activities`, `tasks`, `reports`, `saved_views`, `audit`, `connector_keys`, `connectors_insights` |
| AI | `backend/app/ai/{base,demo,ollama,inbox}.py`, `backend/app/api/v1/ai.py` |
| Services | `duplicates.py`, `report_calcs.py`, `audit.py`, `csv_io.py` |
| Web | `web/src/lib/{api,auth}.ts`, `web/src/app/(app)/*`, `AppNav.tsx` |
| Mobile | `mobile/lib/{main,services/api_client,screens/*}.dart`, `android/.../AndroidManifest.xml` |
| Tests / CI | `backend/tests/*`, `mobile/test/*`, `.github/workflows/ci.yml` |
| Ops | `docker-compose.yml` (Postgres `:5433`), ports API `8002`, web `3002` |

## Deliverables

| File | Purpose |
|------|---------|
| `PRODUCT_OVERVIEW.md` | What the product is, roles, milestones, honest limits |
| `SYSTEM_ARCHITECTURE.md` | Layer diagram (Mermaid), ports, tenancy |
| `ANDROID_MOBILE_DEEP_DIVE.md` | Flutter app deep dive; Android as primary device target |
| `BACKEND_DEEP_DIVE.md` | Full request path: middleware → auth → handlers → DB |
| `DATABASE_DESIGN.md` | ER (Mermaid) from ORM models |
| `AI_IMPLEMENTATION.md` | AIProvider, Demo/Ollama, rules Inbox |
| `TESTING_AND_DEBUGGING.md` | pytest / Flutter / web gates, how to debug |
| `TECHNICAL_DECISIONS_AND_TRADEOFFS.md` | Why choices were made |
| `INTERVIEW_QUESTIONS_AND_ANSWERS.md` | ≥50 grounded Q&A |
| `PROJECT_WALKTHROUGH.md` | 10-min + 2-min scripts |
| `IMPROVEMENT_BACKLOG.md` | Post-M7 gaps from README/MVP_SPEC only |

## Grounding rules

1. Cite real paths/classes/endpoints only.
2. Mark Coming Soon / not implemented honestly (OCR, offline, reminders, MFA, etc.).
3. Do not invent paid APIs, GA claims, or security certification.
4. Do not delete existing `docs/*` ops files.
5. No UI Phase 2 work in this folder beyond documentation.

## Gaps noted during inspection (documented in backlog)

- Demo JWT / localStorage session — not production identity.
- In-process rate limits (login + connector).
- Refresh re-issues access JWT only (not revocable refresh tokens).
- Deals have no `lead_id` (source conversion is lead-centric).
- Flutter: no OCR/offline/reminders; contact/company edit deferred.
- Web token in `localStorage` (`salescrm_demo_token`).
- `DEMO.md` still mentions health version `0.6.0-m6` in one checklist line while code reports `0.7.0-m7`.

## Phase 1 exit criteria

- [x] All listed Markdown files created under `docs/interview-preparation/`
- [x] Mermaid architecture + ER diagrams present
- [x] ≥50 interview Q&A
- [x] No UI modernization started
- [x] No commit/push
