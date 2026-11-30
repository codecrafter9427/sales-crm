# Sales CRM — Backend Deep Dive

**Stack:** FastAPI + Pydantic + SQLAlchemy + Alembic + PostgreSQL  
**Entry:** `backend/app/main.py`  
**Version:** `APP_VERSION = "0.7.0-m7"` in `backend/app/core/version.py`  
**API prefix:** `/api/v1` (`settings.api_prefix`)

## Full request path (authenticated CRM call)

Example: Sales Rep stages a deal — `PATCH /api/v1/deals/{id}/stage`.

```mermaid
sequenceDiagram
  participant C as Client
  participant CID as CorrelationIdMiddleware
  participant CORS as CORSMiddleware
  participant R as deals.update_deal_stage
  participant Dep as get_current_user
  participant OH as assert_owner_access / get_org_stage
  participant Aud as write_audit
  participant DB as SessionLocal / Postgres

  C->>CID: HTTP + optional X-Request-ID
  CID->>CORS: attach request.state.request_id
  CORS->>R: route match
  R->>Dep: HTTPBearer token
  Dep->>Dep: decode_access_token HS256
  Dep->>DB: SELECT User + organization
  Dep-->>R: AuthContext
  R->>DB: db.get(Deal)
  R->>OH: assert_same_org + assert_owner_access
  R->>OH: get_org_stage(pipeline_id=deal.pipeline_id)
  alt Won/Lost without confirm
    R-->>C: 400 confirmation_required
  else OK
    R->>Aud: write_audit stage_change
    R->>DB: commit
    R-->>C: 200 DealOut + X-Request-ID
  end
```

### Step-by-step modules

1. **Middleware (outer → inner as added in Starlette):**  
   - `CorrelationIdMiddleware` (`logging_middleware.py`) — outermost; sets `X-Request-ID`; logs `method/path/status/duration_ms` (no tokens).  
   - `CORSMiddleware` — origins from `CORS_ORIGINS` (default `http://localhost:3002`).

2. **Exception handlers** (`main.py`):  
   - `RequestValidationError` → 422 `{error:{code:validation_error,...}}`  
   - `ApiError` → JSON from `exc.detail`

3. **Router** — `api_router` includes domain routers (`api/v1/__init__.py`).

4. **Dependencies:**  
   - `get_db` → SQLAlchemy session (`core/db.py`)  
   - `get_current_user` → `AuthContext` (`core/deps.py`)  
   - Optional `require_roles(...)` for admin-only actions (connector key mint)

5. **Org helpers** (`api/v1/org_helpers.py`): load entity, `assert_same_org`, optional `assert_owner_access`.

6. **Persistence:** mutate model → optional `write_audit` → `db.commit()` → refresh → Pydantic `*Out`.

7. **Response:** typed response model; middleware adds `X-Request-ID`.

## Auth path (demo login)

`POST /api/v1/auth/demo-login` — `backend/app/api/v1/auth.py`

1. Reject if `ALLOW_DEMO_LOGIN=false` → `403 demo_login_disabled`.  
2. Rate limit key `login:{ip}:{email}` via `check_rate_limit` (in-process).  
3. Password policy: min length unless demo password exempt.  
4. Lookup active user by lowercased email; `verify_password` (PBKDF2-SHA256, 120k).  
5. `create_access_token` with `sub`, `org_id`, `email`, `role`.  
6. Return `DemoLoginResponse` including org name + warning message.

Also: `POST /auth/refresh` (valid access JWT → new access JWT), `GET /auth/me`.

## Router map

| Prefix | Module | Notes |
|--------|--------|-------|
| `/auth` | `auth.py` | demo-login, refresh, me |
| `/contacts` | `contacts.py` | CRUD, duplicates, merge, CSV |
| `/companies` | `companies.py` | Org-scoped CRUD |
| `/leads` | `leads.py` | CRUD + CSV + status filters |
| `/deals` | `deals.py` | CRUD, stage, archive |
| `/pipelines` | `pipelines.py` | list/get/board |
| `/activities` | `activities.py` | create + chronological list |
| `/tasks` | `tasks.py` | CRUD + today |
| `/reports` | `reports.py` | sales + slices + CSV |
| `/ai` | `ai.py` | lead-brief, follow-up-draft, next-actions |
| `/audit` | `audit.py` | org-scoped history read |
| `/saved-views` | `saved_views.py` | user-owned filter presets |
| `/settings/connector-keys` | `connector_keys.py` | Admin mint/list/revoke |
| `/connectors/insights/v1` | `connectors_insights.py` | read-only aggregates |

Health lives **outside** `/api/v1`: `/health`, `/health/ready`.

## Ownership & authorization (M7)

| Mechanism | Where |
|-----------|--------|
| Tenant match | JWT `org_id` vs `User.organization_id`; query filters |
| Cross-tenant hide | `assert_same_org` → 404 |
| Sales Rep list filter | e.g. `Deal.owner_user_id == auth.user_id` in `list_deals` |
| Sales Rep mutate | `assert_owner_access` on PATCH/stage/archive |
| Rep cannot reassign | `update_deal` forbids changing `owner_user_id` away |
| Activity/task refs | `get_org_lead` / `get_org_deal` with ownership when linking |
| Role gates | `require_roles` for connector-key admin ops; Insights staff JWT admin/manager only |

## Production guards

`Settings.assert_production_safe()` on lifespan when `APP_ENV=production`:

- Strong `SECRET_KEY` (≥32, not `change-me…`)  
- `DEBUG=false`  
- `ALLOW_DEMO_LOGIN=false`

## Error shape

```json
{ "error": { "code": "not_found", "message": "Deal not found", "details": null } }
```

Built by `app.core.errors.error_body` / `ApiError`.

## Important services

| Service | Path | Role |
|---------|------|------|
| Audit | `services/audit.py` | Append `AuditEvent` |
| Duplicates | `services/duplicates.py` | Email/phone normalize + groups |
| Report calcs | `services/report_calcs.py` | Pure functions (unit-tested) |
| CSV | `services/csv_io.py` | Import/export helpers |
| Inbox rules | `ai/inbox.py` | Next-best-action collection |
| Rate limit | `core/rate_limit.py` | In-memory windows |
| Connector auth | `core/connector_auth.py` | Env / hashed key / staff JWT |

## Migrations & seed

- Alembic: `backend/alembic/versions/980f2171a961_m1_initial_crm_schema.py`, `20261127_0002_m6_saved_views_connector_keys.py`  
- Seed: `python -m scripts.seed` — demo orgs only (`acme-services`, `other-tenant`)  
- Export helper: `backend/scripts/export_org.py`

## Interview tip

Walk one mutation end-to-end (deal stage) naming: middleware → deps → ownership → Won/Lost confirm → audit → commit. That demonstrates tenancy, authz, and audit in one path.
