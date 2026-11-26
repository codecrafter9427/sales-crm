# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

**Milestone 2 complete (web primary):** org-scoped Contacts/Companies/Leads/Deals CRUD, pipeline Kanban with Won/Lost confirmation + totals, activity timeline, tasks, API tests, and web UI for those paths. AI Inbox and Flutter device run remain later milestones.

## Purpose

- Capture and organize leads and deals across a configurable pipeline
- Track activities and tasks with ownership and due dates
- Surface a **Next-best-action Inbox** (differentiator) that prioritizes overdue tasks, stale deals, and leads without a next step (M3)
- Demo locally with free tooling only (no paid APIs required)

## Stack

| Layer | Technology |
|-------|------------|
| Web | Next.js + TypeScript |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic |
| Database | PostgreSQL (UUID primary keys) |
| Mobile | Flutter (optional until M4) |
| AI | `AIProvider` + deterministic `DemoAIProvider`; optional Ollama adapter stub |
| Auth | Demo JWT against seeded users; org claim enforced server-side |

## Project layout

```
products/sales-crm/
  README.md
  MVP_SPEC.md
  .env.example
  docker-compose.yml
  backend/          # FastAPI API
  web/              # Next.js app
  mobile/           # Flutter shell
```

## Prerequisites

- Docker Desktop (for PostgreSQL)
- Python 3.11+
- Node.js 20+ (web)
- Flutter SDK (mobile — can wait)

## Setup

### 1. Environment

```bash
cd products/sales-crm
cp .env.example .env
```

Edit `.env` if needed. Values are local placeholders only.

### 2. Database

```bash
docker compose up -d
```

Starts PostgreSQL on host port `5433` (container `5432`). Healthcheck waits until ready.

### 3. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload --port 8002
```

- Health: `GET http://localhost:8002/health`
- API prefix: `/api/v1`
- OpenAPI: `http://localhost:8002/docs`

### 4. Web

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3002`. Sign in with demo credentials.

### 5. Mobile

Optional. Flutter shell can wait until Milestone 4.

```bash
cd mobile
flutter pub get
flutter run
```

## AI setup

1. Default: `AI_PROVIDER=demo` uses `DemoAIProvider` (deterministic stubs, no network).
2. Optional local Ollama: install [Ollama](https://ollama.com), pull a free open model (e.g. `ollama pull llama3.2`), set `AI_PROVIDER=ollama` and `OLLAMA_BASE_URL` / `OLLAMA_MODEL` in `.env`.
3. Backend-only model calls; typed schemas; no paid LLM APIs.
4. AI endpoints under `/api/v1/ai/*` remain stubs until Milestone 3.

## Demo credentials

All passwords: `demo`

| Email | Role | Notes |
|-------|------|--------|
| `demo@salescrm.local` | Admin | Primary demo org (Acme Field Services) |
| `manager@salescrm.local` | Sales Manager | Same org |
| `rep@salescrm.local` | Sales Rep | Same org — sees assigned records |
| `other@salescrm.local` | Admin | Isolation tenant only — for tenant tests |

Seed includes (primary org): 25 contacts, 10 companies, 15 leads, 12 deals across 6 stages, 18 activities + 12 tasks (30 combined). Fictional data only.

## Milestone 2 demo steps (web)

1. Start Docker Postgres, migrate, seed, and run API on `:8002` (commands above).
2. Run web on `:3002` and sign in as `demo@salescrm.local` / `demo`.
3. **Contacts:** open Contacts → create a company and a contact → select the contact → add a note → confirm the timeline is chronological (oldest first).
4. **Leads:** open Leads → create a lead → filter by status `new` / search by title.
5. **Deals + Pipeline:** open Deals → create a deal → open Pipeline → move the deal across open stages → confirm open totals change → move to **Won** or **Lost**, confirm in the dialog, and verify Won/Lost totals update on the board header.
6. **Tasks:** open Tasks → create a task → mark it complete.
7. Optional API check: `http://localhost:8002/docs` — try `PATCH /deals/{id}/stage` with `confirm_won_lost=true` for Won/Lost.

## Tests

```bash
cd backend
# DB must be up, migrated, and seeded
pytest -q
```

Coverage: `/health`, demo auth, org-scoped contacts, M2 CRUD (companies/contacts/leads/deals/tasks), tenant isolation, pipeline stage change + Won/Lost confirmation + totals, chronological activities.

## Milestones

| # | Focus | Status |
|---|--------|--------|
| **M1** | Env, Docker Postgres, models, Alembic, demo JWT + ≥2 roles, org scoping, seed, `/health`, auth/tenant smoke tests, README | **Done** |
| **M2** | Contacts/companies/leads/deals/tasks CRUD, pipeline Kanban + Won/Lost confirm, activity timeline, web primary workflow, API tests | **Done** (duplicate merge UI polish deferred) |
| **M3** | Ollama + DemoAIProvider wiring, lead brief, follow-up draft, Next-best-action Inbox differentiator | Backlog |
| **M4** | Flutter OCR path, offline drafts, reports/CSV polish, E2E demo recording, lint/type gates | Backlog |

## Known limitations / gaps

- Prototype JWT demo auth only — not production security
- Duplicate detection review/merge UI polish deferred
- CSV import/export and saved views not implemented
- Sales reports endpoints remain Coming Soon
- AI providers do not call live models except via future Ollama wiring (M3)
- Mobile has no offline sync, OCR, or push reminders (M4)
- Unimplemented surfaces (AI Inbox, CSV) stay disabled / Coming Soon

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, acceptance criteria, and backlog.
