# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

**Milestone 4 complete:** UX polish (loading/error/empty), duplicate detection + review/merge (never auto-delete), CSV import/export, sales reports (stage conversion / pipeline by owner), expanded tests, DEMO checklist, and Flutter screens live against the API (Flutter SDK required only for device runs).

## Purpose

- Capture and organize leads and deals across a configurable pipeline
- Track activities and tasks with ownership and due dates
- Surface a **Next-best-action Inbox** that prioritizes overdue tasks, stale deals, and leads without a next step
- Detect duplicate contacts by email/phone and merge with human review
- Demo locally with free tooling only (no paid APIs required)

## Stack

| Layer | Technology |
|-------|------------|
| Web | Next.js + TypeScript |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic |
| Database | PostgreSQL (UUID primary keys) |
| Mobile | Flutter (API-backed shell; SDK required for device run) |
| AI | `AIProvider` + deterministic `DemoAIProvider`; optional Ollama adapter |
| Auth | Demo JWT against seeded users; org claim enforced server-side |

## Project layout

```
products/sales-crm/
  README.md
  MVP_SPEC.md
  DEMO.md
  .env.example
  docker-compose.yml
  backend/          # FastAPI API
  web/              # Next.js app
  mobile/           # Flutter app (API client screens)
```

## Prerequisites

- Docker Desktop (for PostgreSQL)
- Python 3.11+
- Node.js 20+ (web)
- Flutter SDK (mobile device/emulator only — **not required** for web/API demos)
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

### 5. Mobile (optional)

Requires Flutter SDK. See [mobile/README.md](./mobile/README.md).

```bash
cd mobile
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8002
```

If Flutter is not installed, skip — web + API demos are sufficient for M4 acceptance.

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

## Milestone 4 API additions

| Endpoint | Behavior |
|----------|----------|
| `GET /api/v1/contacts/duplicates` | Groups matching normalized email or phone |
| `POST /api/v1/contacts/merge` | Reassign related records; archive secondary; **never hard-delete** |
| `GET /api/v1/contacts/export` | CSV download |
| `POST /api/v1/contacts/import` | CSV upload (`first_name,last_name,...`) |
| `GET /api/v1/leads/export` | CSV download |
| `POST /api/v1/leads/import` | CSV upload (`title,status,notes`) |
| `GET /api/v1/reports/sales` | Stage conversion + pipeline by owner |

## Demo credentials

All passwords: `demo`

| Email | Role | Notes |
|-------|------|--------|
| `demo@salescrm.local` | Admin | Primary demo org (Acme Field Services) |
| `manager@salescrm.local` | Sales Manager | Same org |
| `rep@salescrm.local` | Sales Rep | Same org — sees assigned records |
| `other@salescrm.local` | Admin | Isolation tenant only — for tenant tests |

Seed includes (primary org): 25+ contacts (with intentional email/phone duplicates), 10 companies, 15 leads, 12 deals across 6 stages, 18 activities + 12 tasks, overdue tasks and backdated open deals for Inbox demos. Fictional data only.

## Demo steps

Follow the scripted checklist in [DEMO.md](./DEMO.md). Short path:

1. Start Docker Postgres, migrate, seed, API `:8002`, web `:3002`.
2. Sign in as `demo@salescrm.local` / `demo`.
3. **Duplicates** → review seeded match → confirm merge (secondary archived).
4. **Contacts / Leads** → export CSV; import a one-row CSV.
5. **Reports** → stage conversion + by-owner tables.
6. **Pipeline** → confirm Won/Lost modal before totals change.
7. **Inbox** → create task from a prioritized item.
8. Optional: Flutter create lead → appears on web.

## Tests & quality gates

```bash
cd backend
# DB must be up, migrated, and seeded
pytest -q

cd ../web
npm run typecheck
npm run lint
```

Coverage: health/auth/tenant, M2 CRM CRUD + Won/Lost, M3 AI/Inbox, **M4 duplicates/merge/CSV/reports**.

## Architecture notes

- Every business record is `organization_id`-scoped; JWT `org_id` enforced server-side
- Sales Rep lists filter by owner/assignee where applicable
- Archive preferred over hard-delete for contacts/leads/deals
- Error shape: `{error:{code,message,details}}`
- Monetary values use decimal types; timestamps UTC

## Milestones

| # | Focus | Status |
|---|--------|--------|
| **M1** | Env, Docker Postgres, models, Alembic, demo JWT + ≥2 roles, org scoping, seed, `/health`, auth/tenant smoke tests, README | **Done** |
| **M2** | Contacts/companies/leads/deals/tasks CRUD, pipeline Kanban + Won/Lost confirm, activity timeline, web primary workflow, API tests | **Done** |
| **M3** | AIProvider + DemoAIProvider + optional Ollama, lead brief, follow-up draft, Next-best-action Inbox + web UI + tests | **Done** |
| **M4** | UX polish, duplicates/merge, CSV, sales reports, Flutter API screens, DEMO.md, lint/type gates | **Done** |

## Known limitations / gaps

- Prototype JWT demo auth only — not production security
- Saved views not implemented
- Source conversion / won-lost reason charts are not separate report tabs (stage + by-owner cover the M4 “if feasible” reports)
- Flutter OCR, offline drafts, and in-app reminders remain Coming Soon
- Ollama path is best-effort generate + schema check; complex prompts/validation still light
- Stale-deal assistant narrative is embedded in Inbox reasons (no separate `/ai/stale-deal` route)

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, acceptance criteria, and backlog.
