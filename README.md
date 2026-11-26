# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

This repository folder is a **portfolio MVP skeleton**. Core CRM workflows, OCR, offline sync, and real AI pipelines are intentionally stubbed or marked Coming Soon.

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
| Mobile | Flutter |
| AI | `AIProvider` interface + deterministic `DemoAIProvider`; optional local Ollama adapter stub |
| Auth | Demo login placeholder only |

## Project layout

```
products/sales-crm/
  README.md
  MVP_SPEC.md
  .env.example
  docker-compose.yml
  backend/          # FastAPI API skeleton
  web/              # Next.js app shell
  mobile/           # Flutter shell
```

## Prerequisites

- Docker Desktop (for PostgreSQL)
- Python 3.11+
- Node.js 20+
- Flutter SDK (for mobile shell)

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

Starts PostgreSQL only on port `5433` (mapped from container `5432`).

### 3. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

- Health: `GET http://localhost:8002/health`
- API prefix: `/api/v1`
- OpenAPI: `http://localhost:8002/docs`

Migrations and seed scripts are placeholders (Milestone 1). Do not expect full schema or seed data yet.

### 4. Web

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3002`. Demo login is a client-side placeholder. CRM routes (contacts, leads, deals, pipeline, tasks) are marked **Coming Soon**.

### 5. Mobile

```bash
cd mobile
flutter pub get
flutter run
```

Shows Today’s tasks and pipeline summary stubs only.

## AI setup

1. Default: `AI_PROVIDER=demo` uses `DemoAIProvider` (deterministic stubs, no network).
2. Optional local Ollama: install [Ollama](https://ollama.com), pull a free open model (e.g. `ollama pull llama3.2`), set `AI_PROVIDER=ollama` and `OLLAMA_BASE_URL` / `OLLAMA_MODEL` in `.env`.
3. Backend-only model calls; typed schemas; no paid LLM APIs.
4. AI endpoints under `/api/v1/ai/*` return stub responses until Milestone 3.

## Demo credentials (placeholder)

| Field | Value |
|-------|--------|
| Email | `demo@salescrm.local` |
| Password | `demo` |

Not wired to real session/JWT yet.

## Milestones

1. **Scaffold** — repo, env, Docker Postgres, health, demo login shell, Coming Soon routes *(current)*
2. **Core CRM** — migrations, seed, contacts/companies/leads/deals/tasks CRUD, pipeline Kanban
3. **AI + differentiator** — Ollama/demo providers, lead brief, follow-up draft, Next-best-action Inbox
4. **Polish** — mobile OCR stub path, offline drafts, tests, README demo recording

## Known limitations

- No real authentication, tenant enforcement, or seed data yet
- CRM entity APIs return Coming Soon stubs
- AI providers do not call models except via future Ollama wiring
- Mobile has no offline sync, OCR, or push reminders
- Duplicate detection, CSV import/export, and reports are backlog
- Prototype security only — not production-ready

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, acceptance criteria, and backlog.
