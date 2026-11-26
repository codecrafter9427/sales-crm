# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

**Milestone 3 complete:** AI lead brief, follow-up drafts (never auto-sent), and the **Next-best-action Inbox** differentiator on web + API, with `DemoAIProvider` (default) and optional local Ollama. Flutter device run remains Milestone 4.

## Purpose

- Capture and organize leads and deals across a configurable pipeline
- Track activities and tasks with ownership and due dates
- Surface a **Next-best-action Inbox** that prioritizes overdue tasks, stale deals, and leads without a next step
- Demo locally with free tooling only (no paid APIs required)

## Stack

| Layer | Technology |
|-------|------------|
| Web | Next.js + TypeScript |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic |
| Database | PostgreSQL (UUID primary keys) |
| Mobile | Flutter (optional until M4) |
| AI | `AIProvider` + deterministic `DemoAIProvider`; optional Ollama adapter |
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
- Optional: [Ollama](https://ollama.com) for local open-model inference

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

## AI setup (works without Ollama)

1. **Default (recommended for demos):** leave `AI_PROVIDER=demo`. `DemoAIProvider` returns deterministic, explainable responses with **no network and no model install**.
2. **Optional local Ollama:** install [Ollama](https://ollama.com), pull a free open model (e.g. `ollama pull llama3.2`), set in `.env`:
   - `AI_PROVIDER=ollama`
   - `OLLAMA_BASE_URL=http://localhost:11434`
   - `OLLAMA_MODEL=llama3.2`
3. If Ollama is selected but unreachable or returns invalid JSON, the adapter **falls back to DemoAIProvider** automatically.
4. Backend-only model calls; typed request/response schemas; AI content is labeled; **no paid LLM or email APIs**.
5. Follow-up drafts are **never auto-sent** (`requires_confirmation=true`, `auto_sent=false`). Users edit/copy in the UI.
6. Endpoints (auth required):
   - `POST /api/v1/ai/lead-brief` — summarize authorized lead notes + recent activity
   - `POST /api/v1/ai/follow-up-draft` — tailored draft message
   - `POST /api/v1/ai/next-actions` — rules-first Next-best-action Inbox with explainable reasons

## Demo credentials

All passwords: `demo`

| Email | Role | Notes |
|-------|------|--------|
| `demo@salescrm.local` | Admin | Primary demo org (Acme Field Services) |
| `manager@salescrm.local` | Sales Manager | Same org |
| `rep@salescrm.local` | Sales Rep | Same org — sees assigned records |
| `other@salescrm.local` | Admin | Isolation tenant only — for tenant tests |

Seed includes (primary org): 25 contacts, 10 companies, 15 leads, 12 deals across 6 stages, 18 activities + 12 tasks (30 combined), including overdue tasks and backdated open deals for Inbox demos. Fictional data only.

## Milestone 3 demo steps (web)

1. Start Docker Postgres, migrate, seed, and run API on `:8002` (commands above).
2. Run web on `:3002` and sign in as `demo@salescrm.local` / `demo`.
3. **Inbox:** open **Inbox** → confirm prioritized items with a **Why** reason → click **Create task** on an item → confirm the task appears under Tasks.
4. **Lead brief:** open **Leads** → select a lead → **Lead brief** → confirm summary/key points reference authorized notes/activity.
5. **Follow-up draft:** on the same lead → set an objective → **Draft message** → edit subject/body → **Copy draft**. Nothing is emailed.
6. Optional API check: `http://localhost:8002/docs` — try `/ai/next-actions` and `/ai/follow-up-draft` with a Bearer token.

## Tests

```bash
cd backend
# DB must be up, migrated, and seeded
pytest -q
```

Coverage: `/health`, demo auth, org-scoped CRUD, pipeline stage/Won-Lost, chronological activities, **DemoAIProvider**, **inbox prioritization reasons**, **AI endpoint auth/tenant isolation**, create-task-from-inbox.

## Milestones

| # | Focus | Status |
|---|--------|--------|
| **M1** | Env, Docker Postgres, models, Alembic, demo JWT + ≥2 roles, org scoping, seed, `/health`, auth/tenant smoke tests, README | **Done** |
| **M2** | Contacts/companies/leads/deals/tasks CRUD, pipeline Kanban + Won/Lost confirm, activity timeline, web primary workflow, API tests | **Done** |
| **M3** | AIProvider + DemoAIProvider + optional Ollama, lead brief, follow-up draft, Next-best-action Inbox + web UI + tests | **Done** |
| **M4** | Flutter OCR path, offline drafts, reports/CSV polish, E2E demo recording, lint/type gates | Backlog |

## Known limitations / gaps

- Prototype JWT demo auth only — not production security
- Duplicate detection review/merge UI polish deferred
- CSV import/export and saved views not implemented
- Sales reports endpoints remain Coming Soon
- Ollama path is best-effort generate + schema check; complex prompts/validation still light
- Stale-deal assistant narrative is embedded in Inbox reasons (no separate `/ai/stale-deal` route)
- Mobile has no offline sync, OCR, or push reminders (M4)

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, acceptance criteria, and backlog.
