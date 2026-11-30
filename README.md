# Sales CRM

Lightweight CRM for small service businesses and B2B teams to manage contacts, companies, leads, deals, and follow-ups.

**Milestone 7 (production readiness):** Sales Rep ownership on mutations, lead/deal audit history API + web Audit page, structured request logs, deploy/data-protection docs, CI (standalone) + Flutter test job. OCR / offline / reminders remain Coming Soon. Not security-certified or GA.

## Purpose

- Capture and organize leads and deals across a configurable pipeline
- Track activities and tasks with ownership and due dates
- Surface a **Next-best-action Inbox** that prioritizes overdue tasks, stale deals, and leads without a next step
- Detect duplicate contacts by email/phone and merge with human review
- Save/apply list filter views; chart source conversion and close reasons
- Expose org-scoped read-only aggregates for Business Insights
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
  docs/BACKUP.md
  docs/DEPLOY.md
  docs/AUTH_PROVISIONING.md
  docs/DATA_PROTECTION.md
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

**Production guards:** when `APP_ENV=production`, the API refuses to start unless `DEBUG=false`, `ALLOW_DEMO_LOGIN=false`, and `SECRET_KEY` is a strong non-placeholder (≥32 chars).

### 2. Database

```bash
docker compose up -d
```

Starts PostgreSQL on host port `5433` (container `5432`). Healthcheck waits until ready. See [docs/BACKUP.md](./docs/BACKUP.md) for `pg_dump` / `pg_restore`.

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
- Ready (DB): `GET http://localhost:8002/health/ready`
- API prefix: `/api/v1`
- OpenAPI: `http://localhost:8002/docs`
- Version: **0.7.0-m7**

### 4. Web

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3002`. Sign in with demo credentials.

### 5. Mobile (optional)

Requires Flutter SDK. See [mobile/README.md](./mobile/README.md).

## Insights connector (read-only)

Business Insights pulls live aggregates over HTTP — **no shared database**.

| Method | Path |
|--------|------|
| GET | `/api/v1/connectors/insights/v1/health` |
| GET | `/api/v1/connectors/insights/v1/summary` |
| GET | `/api/v1/connectors/insights/v1/pipeline-by-stage` |
| GET | `/api/v1/connectors/insights/v1/source-conversion` |
| GET | `/api/v1/connectors/insights/v1/won-lost-reasons` |

**Auth (Bearer):**

1. **Preferred:** Admin mints a key via `POST /api/v1/settings/connector-keys` — raw secret returned once, **hashed at rest** (`connector_api_keys`). Revoke with `POST .../connector-keys/{id}/revoke`.
2. **Env fallback:** `INSIGHTS_CONNECTOR_TOKEN` + `INSIGHTS_CONNECTOR_ORG_ID` (org UUID scope).
3. **Demo:** Admin / Sales Manager user JWT (Sales Rep denied).

Responses include `api_version: "insights.v1"`, `organization_id`, and `generated_at`. Amounts are decimal strings; rates are 0–1 (4 dp). Source conversion is **lead-centric** (not deal revenue by source).

## AI setup (works without Ollama)

1. **Default:** leave `AI_PROVIDER=demo`.
2. **Optional Ollama:** set `AI_PROVIDER=ollama` plus base URL/model.
3. Follow-up drafts are **never auto-sent**.

## Demo credentials

All passwords: `demo` (exempt from min-length policy while `ALLOW_DEMO_LOGIN=true`)

| Email | Role | Notes |
|-------|------|--------|
| `demo@salescrm.local` | Admin | Primary demo org (Acme Field Services) |
| `manager@salescrm.local` | Sales Manager | Same org |
| `rep@salescrm.local` | Sales Rep | Same org — sees assigned records |
| `other@salescrm.local` | Admin | Isolation tenant only — for tenant tests |

## Demo steps

Follow [DEMO.md](./DEMO.md). Short path for **M6**:

1. Migrate + seed + API `:8002` + web `:3002`.
2. Reports → source conversion + won/lost charts → CSV export.
3. Leads/Deals → save/apply a filter view.
4. Optional: mint connector key; `GET .../connectors/insights/v1/summary` with Bearer key.

## Tests & quality gates

```bash
cd backend
# DB must be up, migrated, and seeded
pytest -q

cd ../web
npm run typecheck
npm run lint
```

CI workflow: `.github/workflows/ci.yml` (pytest + web typecheck/lint).

Coverage: health/auth/tenant, M2–M5 suites, M6 reports/views/connector/hardening, **M7** Sales Rep authz + audit + pipeline regression.

## Architecture notes

- Every business record is `organization_id`-scoped; JWT `org_id` enforced server-side
- Sales Rep lists/reports filter by owner/assignee where applicable
- Archive preferred over hard-delete for contacts/leads/deals
- Password hashing: PBKDF2-SHA256 (120k iterations); login rate-limited in-process
- Sales Rep ownership enforced on lead/deal/contact mutate + activity/task lead/deal refs
- Audit events for stage_change, lead/deal updates, archives; `GET /api/v1/audit`
- Request logs with `X-Request-ID` (no passwords/tokens in logs)
- Optional `POST /api/v1/auth/refresh` from a still-valid access JWT
- Error shape: `{error:{code,message,details}}`

## Milestones

| # | Focus | Status |
|---|--------|--------|
| **M1** | Env, Docker Postgres, models, Alembic, demo JWT, org scoping, seed, `/health` | **Done** |
| **M2** | Core CRM CRUD, pipeline Kanban + Won/Lost, activities/tasks | **Done** |
| **M3** | AIProvider, lead brief, follow-up draft, Next-best-action Inbox | **Done** |
| **M4** | UX polish, duplicates/merge, CSV, sales reports, Flutter shell | **Done** |
| **M5** | Flutter deal stage / activity / follow-up workflow | **Done** |
| **M6** | Saved views, source/won-lost reports + charts/CSV, hardening, Insights connector | **Done** |
| **M7** | Authz/audit/ops readiness for controlled pilots | **Done (hardening)** |

## Known limitations / gaps

- Demo JWT is local-only; staging/prod must set `ALLOW_DEMO_LOGIN=false` ([docs/AUTH_PROVISIONING.md](./docs/AUTH_PROVISIONING.md))
- Rate limit is process-local; refresh tokens are not separately revocable
- Flutter OCR, offline drafts, and in-app reminders remain Coming Soon
- Do **not** claim security certification or general availability
- CI workflow assumes this folder as Git root (standalone paths)

See [MVP_SPEC.md](./MVP_SPEC.md) for roles, entities, API groups, and acceptance criteria.
