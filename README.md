# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

**Milestone 1 complete:** Docker Postgres, SQLAlchemy models, Alembic migrations, demo JWT auth with org scoping, seed data, `/health`, and auth/tenant smoke tests. Full CRM workflows (Kanban, merge, AI briefs) are deferred to later milestones.

## Purpose

- Capture and organize leads and deals across a configurable pipeline
- Track activities and tasks with ownership and due dates
- Surface a **Next-best-action Inbox** (differentiator) that prioritizes overdue tasks, stale deals, and leads without a next step
- Demo locally with free tooling only (no paid APIs required)

## Stack

| Layer | Technology |
|-------|------------|
| Web | Next.js + TypeScript |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic |
| Database | PostgreSQL (UUID primary keys) |
| Mobile | Flutter (optional for M1) |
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
  web/              # Next.js app shell
  mobile/           # Flutter shell
```

## Prerequisites

- Docker Desktop (for PostgreSQL)
- Python 3.11+
- Node.js 20+ (web shell)
- Flutter SDK (mobile — can wait until later milestones)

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
- Auth: `POST /api/v1/auth/demo-login`, `GET /api/v1/auth/me`
- Org-scoped contacts list: `GET /api/v1/contacts` (Bearer required)

### 4. Web

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3002`. Sign in with demo credentials. Most CRM routes remain **Coming Soon** until Milestone 2.

### 5. Mobile

Optional for Milestone 1. Flutter shell shows Today’s tasks / pipeline stubs only.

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
| `rep@salescrm.local` | Sales Rep | Same org |
| `other@salescrm.local` | Admin | Isolation tenant only — for tenant tests |

Seed includes (primary org): 25 contacts, 10 companies, 15 leads, 12 deals across 6 stages, 18 activities + 12 tasks (30 combined). Fictional data only.

## Tests

```bash
cd backend
# DB must be up, migrated, and seeded
pytest -q
```

Smoke coverage: `/health`, invalid login, multi-role login, contacts auth required, org-scoped lists, cross-tenant contact get → 404.

## Milestones

| # | Focus | Status |
|---|--------|--------|
| **M1** | Env, Docker Postgres, models, Alembic, demo JWT + ≥2 roles, org scoping, seed, `/health`, auth/tenant smoke tests, README | **Done** |
| **M2** | Contacts/companies/leads/deals/tasks CRUD, pipeline Kanban + Won/Lost confirm, activity timeline, duplicate review/merge, web primary workflow | Backlog |
| **M3** | Ollama + DemoAIProvider wiring, lead brief, follow-up draft, Next-best-action Inbox differentiator | Backlog |
| **M4** | Flutter OCR path, offline drafts, reports/CSV polish, E2E demo recording, lint/type gates | Backlog |

## Known limitations

- Prototype JWT demo auth only — not production security
- Contact create/update and other CRM mutations are Coming Soon (M2)
- Pipeline Kanban, duplicate merge, CSV, reports not implemented
- AI providers do not call live models except via future Ollama wiring (M3)
- Mobile has no offline sync, OCR, or push reminders (M4)
- No fake functional buttons — unimplemented UI marked Coming Soon

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, acceptance criteria, and backlog.
