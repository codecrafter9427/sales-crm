# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

**Milestone 5 complete:** Flutter mobile deal workflow — update stage (Won/Lost confirm), record activity, create follow-up task — against existing APIs with no web required and no DB migration. OCR / offline / reminders remain Coming Soon.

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
| Mobile | Flutter (API-backed deal workflow; SDK required for device runs) |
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
  mobile/           # Flutter app (deal workflow + leads + today)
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

If Flutter is not installed, skip — web + API demos remain sufficient for non-mobile acceptance.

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

## Milestone 5 mobile APIs (reuse)

| Endpoint | Mobile use |
|----------|------------|
| `GET /api/v1/pipelines/{id}/board` | Stages + deals + open/won/lost totals |
| `PATCH /api/v1/deals/{id}/stage` | Stage move; Won/Lost needs `confirm_won_lost=true` |
| `POST /api/v1/activities` | Log call/meeting/email/note on a deal |
| `POST /api/v1/tasks` | Create follow-up linked to `deal_id` |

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

Follow the scripted checklist in [DEMO.md](./DEMO.md). Short path for **M5 mobile**:

1. Start Docker Postgres, migrate, seed, API `:8002`.
2. `flutter run` (see mobile README).
3. Pipeline → tap a deal → change mid-stage → confirm Won/Lost once → log activity → create follow-up → check Today tab.
4. Optional: web Pipeline/Inbox/duplicates/CSV as in prior milestones.

## Tests & quality gates

```bash
cd backend
# DB must be up, migrated, and seeded
pytest -q

cd ../web
npm run typecheck
npm run lint

# optional if Flutter SDK installed
cd ../mobile
flutter test
```

Coverage: health/auth/tenant, M2 CRM CRUD + Won/Lost, M3 AI/Inbox, M4 duplicates/merge/CSV/reports, **M5 deal workflow contract** (stage + activity + task).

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
| **M5** | Flutter deal stage / activity / follow-up task workflow; board+Today refresh; docs + tests | **Done** |

## Known limitations / gaps

- Prototype JWT demo auth only — not production security
- Saved views not implemented
- Source conversion / won-lost reason charts are not separate report tabs (stage + by-owner cover the M4 “if feasible” reports)
- Flutter OCR, offline drafts, and in-app reminders remain Coming Soon (M6)
- Ollama path is best-effort generate + schema check; complex prompts/validation still light
- Stale-deal assistant narrative is embedded in Inbox reasons (no separate `/ai/stale-deal` route)

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, acceptance criteria, and backlog.
