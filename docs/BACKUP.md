# Sales CRM — Backup & Restore

Local PostgreSQL only (Docker Compose port **5433**). No paid cloud backup services.

## Backup

From the host (with `docker compose` running):

```bash
cd products/sales-crm
docker compose exec -T postgres pg_dump -U salescrm -d salescrm -Fc > backup_salescrm.dump
```

Plain SQL alternative:

```bash
docker compose exec -T postgres pg_dump -U salescrm -d salescrm > backup_salescrm.sql
```

Store dumps outside the repo; never commit database dumps with customer-like data.

## Restore

```bash
# Custom format (-Fc)
docker compose exec -T postgres pg_restore -U salescrm -d salescrm --clean --if-exists < backup_salescrm.dump

# Or SQL
docker compose exec -T postgres psql -U salescrm -d salescrm < backup_salescrm.sql
```

After restore, re-run migrations only if the dump is older than `alembic` head:

```bash
cd backend
alembic upgrade head
```

## What to back up

| Asset | Notes |
|-------|--------|
| PostgreSQL volume `salescrm_pgdata` | Authoritative CRM data |
| `.env` | Secrets/config — back up separately, never commit |
| Connector API keys | Raw secrets are shown once; hashed at rest — rotate if dump is lost |

## Health after restore

- `GET /health` — process liveness
- `GET /health/ready` — DB ping

## Verified restore checklist (pilot)

1. Create a disposable Postgres (or wipe a staging volume).
2. Restore the dump (`pg_restore` or `psql` as above).
3. `alembic upgrade head` if the dump predates current migrations.
4. Confirm `GET /health/ready` returns `database: ok`.
5. Spot-check: login (or provisioned user), list leads/deals counts, one audit event.
6. Record date, dump filename, and operator in the ops log.

## Schedule recommendation

Daily dump for staging/pilot; retain 14–30 days; never commit dumps to git.
