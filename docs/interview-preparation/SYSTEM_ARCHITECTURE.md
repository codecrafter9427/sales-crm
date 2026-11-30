# Sales CRM — System Architecture

Code-grounded view of how web, mobile, API, and Postgres interact at **0.7.0-m7**.

## Runtime topology

```mermaid
flowchart LR
  subgraph clients [Clients]
    Web["Next.js web\n:3002"]
    Flutter["Flutter mobile\nAndroid primary"]
    Insights["Business Insights\nHTTP consumer"]
  end

  subgraph api [FastAPI :8002]
    MW["CorrelationIdMiddleware\n+ CORS"]
    V1["/api/v1/*"]
    Health["/health\n/health/ready"]
  end

  subgraph data [Data]
    PG[("PostgreSQL 16\nhost :5433")]
  end

  subgraph optional [Optional local]
    Ollama["Ollama\n:11434"]
  end

  Web -->|Bearer JWT\nlocalStorage| MW
  Flutter -->|Bearer JWT\nApiClient| MW
  Insights -->|connector key /\nenv token / staff JWT| V1
  MW --> V1
  MW --> Health
  V1 --> PG
  Health --> PG
  V1 -.->|AI_PROVIDER=ollama| Ollama
```

## Process layout

| Process | How started | Default |
|---------|-------------|---------|
| Postgres | `docker compose up -d` | `salescrm-postgres`, volume `salescrm_pgdata` |
| API | `uvicorn app.main:app --reload --port 8002` | `backend/app/main.py` |
| Web | `npm run dev` → `next dev -p 3002` | App Router under `web/src/app` |
| Mobile | `flutter run --dart-define=API_BASE_URL=...` | Default Android emulator URL `http://10.0.2.2:8002` |

## Layering (backend)

```mermaid
flowchart TB
  R[HTTP Request] --> CID[CorrelationIdMiddleware]
  CID --> CORS[CORSMiddleware]
  CORS --> RT[api_router /api/v1]
  RT --> DEP[get_current_user / connector auth]
  DEP --> H[Route handler]
  H --> OH[org_helpers / ownership]
  H --> SVC[services: audit, duplicates,\nreport_calcs, csv_io, inbox rules]
  H --> AI[AIProvider registry]
  OH --> ORM[SQLAlchemy Session]
  SVC --> ORM
  AI --> ORM
  ORM --> PG[(PostgreSQL)]
```

Key modules:

- Entry: `backend/app/main.py` — lifespan calls `settings.assert_production_safe()`.
- Router aggregate: `backend/app/api/v1/__init__.py`.
- Auth context: `AuthContext` in `backend/app/core/deps.py`.
- Settings: `backend/app/core/config.py` (env + `.env` / `../.env`).
- Models: `backend/app/models/{organization,crm,enums,base}.py`.

## Tenancy model

1. Every business row carries `organization_id` (`OrgScopedMixin`).
2. JWT payload includes `sub`, `org_id`, `email`, `role`, `exp`, `iat` (`create_access_token` in `security.py`).
3. `get_current_user` loads `User`, checks `is_active`, and rejects if `user.organization_id != token org_id` (`tenant_mismatch` → 403).
4. Handlers filter queries by `auth.organization_id`; cross-tenant IDs return **404** via `assert_same_org` (existence leak avoidance).
5. Sales Reps additionally filtered by ownership (`assert_owner_access` / list filters).

## Client architecture (web)

```mermaid
sequenceDiagram
  participant Browser
  participant Login as login/page.tsx
  participant Auth as lib/auth.ts
  participant API as lib/api.ts
  participant FastAPI

  Browser->>Login: email/password
  Login->>FastAPI: POST /api/v1/auth/demo-login
  FastAPI-->>Login: access_token
  Login->>Auth: saveDemoSession(token, email)
  Note over Auth: localStorage keys\nsalescrm_demo_token / email
  Browser->>API: apiFetch(path)
  API->>Auth: getDemoToken()
  API->>FastAPI: Authorization Bearer
```

- API base: `NEXT_PUBLIC_API_BASE_URL` or `http://localhost:8002`.
- App shell: `web/src/app/(app)/layout.tsx` + `AppNav` routes (Dashboard → Audit).

## Client architecture (Flutter)

```mermaid
flowchart TB
  Main[main.dart SalesCrmApp] --> Shell[HomeShell]
  Shell -->|demoLogin on init| Client[ApiClient]
  Shell --> Today[TodayTasksScreen]
  Shell --> Pipe[PipelineSummaryScreen]
  Shell --> Leads[LeadsScreen]
  Pipe --> Detail[DealDetailScreen]
  Detail --> Client
  Today --> Client
  Leads --> Client
  Client --> HTTP[package:http]
  HTTP --> FastAPI
```

- No local persistence layer; online API-backed.
- Android: `INTERNET` permission; applicationId `com.businessai.salescrm` (M7 hardening).

## Cross-product boundary

Business Insights consumes **read-only HTTP** under `/api/v1/connectors/insights/v1/*` — **no shared database**. Auth order in `connector_auth.py`: env token → hashed `connector_api_keys` → admin/manager JWT.

## Health & observability

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Liveness: `status`, `service=sales-crm`, `version=0.7.0-m7` |
| `GET /health/ready` | DB `SELECT 1` or 503 `unavailable` |
| `X-Request-ID` | Set/propagated by `CorrelationIdMiddleware`; access log without passwords/tokens |

## What this architecture deliberately avoids

- Shared DB with other portfolio products.
- Paid cloud AI or email providers.
- Hard deletes for primary CRM entities (archive + audit).
- Auto-sending AI follow-ups (`auto_sent: false` enforced in `ai.py`).
