# Sales CRM — Testing and Debugging

## Quality gates (local)

```bash
# Postgres up, migrated, seeded
cd backend && pytest -q

cd ../web && npm run typecheck && npm run lint

# optional
cd ../mobile && flutter test
```

## CI (`.github/workflows/ci.yml`)

| Job | Steps |
|-----|-------|
| `backend` | Postgres 16 service on `:5433`, pip install, advisory `pip-audit`, alembic + seed, `pytest -q` |
| `web` | Node 20, `npm ci`, advisory `npm audit`, typecheck, lint |
| `mobile` | Flutter stable, `flutter pub get`, `flutter test` |

Assumes **this folder as Git root** (standalone paths). Nested monorepo needs a wrapper workflow.

## Backend test layout

Fixtures (`tests/conftest.py`): `TestClient(app)`; tokens for admin / manager / rep / other-tenant via demo-login.

| File | Focus |
|------|--------|
| `test_health_auth_tenant.py` | Health, login, `/me`, auth required, org scoping, cross-tenant 404 |
| `test_crm_m2.py` | Company/contact/lead/deal CRUD, stage→pipeline totals, activity chronology, tasks |
| `test_ai_m3.py` | DemoAI unit tests, inbox reason/priority, AI auth, create task from inbox path |
| `test_m4_polish.py` | Duplicates/merge (no hard delete), CSV, sales reports |
| `test_m5_deal_workflow.py` | Stage + activity + follow-up task API flow |
| `test_m6_report_calcs.py` | Pure `report_calcs` (no DB) |
| `test_m6_reports_api.py` | Reports API, isolation, rep scoping, CSV |
| `test_m6_saved_views.py` | CRUD + org isolation |
| `test_m6_insights_connector.py` | JWT modes, key lifecycle, env token, rep forbidden |
| `test_m6_hardening.py` | Password policy, rate limit, refresh, health ready, production settings |
| `test_m7_authz_audit.py` | Rep cannot mutate others; audit writes; pipeline regression; version |

Prerequisite: DB migrated + seeded (tests expect demo users/data).

## Flutter tests

| File | Approach |
|------|----------|
| `mobile/test/deal_workflow_test.dart` | `FakeApiClient` subclass; Won/Lost confirmation; activity/task calls |
| `mobile/test/widget_test.dart` | Widget smoke |

No integration test against live API in CI (unit/widget only).

## Web checks

- `tsc --noEmit` — types for App Router + `lib/api.ts`  
- `next lint` — ESLint  
- No Playwright/Cypress suite in-repo

## Debugging playbook

### API won’t start

1. Check `APP_ENV` / production guards (`assert_production_safe`).  
2. Verify `.env` `DATABASE_URL` → `localhost:5433`.  
3. `docker compose ps` + healthcheck.  
4. `alembic current` / `upgrade head`.

### 401 / tenant issues

1. Decode JWT claims mentally: `sub`, `org_id`, `role`.  
2. Compare with `GET /api/v1/auth/me`.  
3. Cross-tenant access should look like **404 not_found**, not 403 (by design).  
4. Sales Rep: confirm `owner_user_id` matches.

### Inbox empty / wrong

1. Seed overdue tasks, stale deals, leads without open tasks.  
2. Call `POST /api/v1/ai/next-actions` with admin vs rep tokens.  
3. Inspect `kind` / `reason` fields — rules live in `ai/inbox.py`.

### Won/Lost blocked

Expect `400 confirmation_required` unless `confirm_won_lost: true`. Check web modal / Flutter dialog.

### Mobile network

- Android emulator: `API_BASE_URL=http://10.0.2.2:8002`  
- Physical device: LAN IP of host; ensure firewall allows `8002`  
- CORS is browser-only; Flutter uses raw HTTP

### Correlation

Capture response header `X-Request-ID` and grep API logs (`sales_crm.access`).

### Insights connector 401

Order: env token → `scrm_` hashed key → admin/manager JWT. Rep JWT must fail. Revoked keys fail. Check rate limit window.

## Common gotchas

| Symptom | Cause |
|---------|--------|
| pytest auth failures | Seed not run / wrong DB |
| DEMO.md health `0.6.0-m6` | Doc drift; code is `0.7.0-m7` |
| Rate-limit flakes in tests | Monkeypatched in `test_login_rate_limit` — real in-process bucket shared |
| Web blank lists | Missing token in localStorage / API down |
| Flutter “API offline” | Wrong base URL or backend not running |
