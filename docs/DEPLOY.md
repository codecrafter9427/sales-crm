# Sales CRM — Deploy, migrate, rollback (M7)

Self-hosted / free tooling only. **Do not** treat this as generally available or certified secure.

## Environments

| Env | `APP_ENV` | Notes |
|-----|-----------|--------|
| Local / demo | `development` | `ALLOW_DEMO_LOGIN=true`, placeholder `SECRET_KEY` OK |
| Staging / pilot | `production` | `DEBUG=false`, `ALLOW_DEMO_LOGIN=false`, strong `SECRET_KEY` (≥32 chars, not `change-me…`) |
| Production | `production` | Same guards; distinct DB volume; never re-seed demo orgs |

See `.env.example` production checklist and [AUTH_PROVISIONING.md](./AUTH_PROVISIONING.md).

## Release steps (API + web)

1. Back up Postgres ([BACKUP.md](./BACKUP.md)).
2. Set env from a secret store (never commit `.env`).
3. `cd backend && pip install -r requirements.txt`
4. `alembic upgrade head`
5. Start API: `uvicorn app.main:app --host 0.0.0.0 --port 8002`
6. `cd web && npm ci && npm run build && npm start`
7. Smoke: `GET /health`, `GET /health/ready`, demo-login **disabled** in staging/prod.

Optional: point a reverse proxy at `:8002` / `:3002` with TLS termination.

## Database migrate

```bash
cd backend
alembic upgrade head
alembic current
```

## Rollback

1. Take a fresh backup before migrating.
2. Prefer **restore from backup** ([BACKUP.md](./BACKUP.md)) for pilot safety.
3. Alembic downgrade (one revision) only when the revision’s `downgrade()` is reviewed:

```bash
cd backend
alembic history
alembic downgrade -1
```

Document which revision you rolled back from/to in the incident log.

## Demo data reset (safe)

`python -m scripts.seed` **only** clears organizations with slugs `acme-services` and `other-tenant`.

- **Never** give a pilot customer those slugs.
- **Never** run seed against a database that holds real customer orgs unless you intend to wipe demo tenants only.
- For a full wipe of a disposable DB: drop volume / recreate DB, migrate, then seed.

## Incident basics

1. Note `X-Request-ID` from the failing response/logs.
2. Check `/health` and `/health/ready`.
3. Restore from last known-good dump if data corruption suspected.
4. Re-deploy previous API image/commit after rollback.

## Health

- Liveness: `GET /health`
- Readiness (DB): `GET /health/ready`
