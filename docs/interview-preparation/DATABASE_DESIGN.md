# Sales CRM — Database Design

**Engine:** PostgreSQL 16 (`docker-compose.yml`)  
**ORM:** SQLAlchemy 2.x mapped columns  
**Keys:** UUID primary keys (`uuid.uuid4`)  
**Tenancy:** `organization_id` on business tables via `OrgScopedMixin`  
**Timestamps:** `created_at` / `updated_at` via `TimestampMixin` (timezone-aware)

Models: `backend/app/models/organization.py`, `backend/app/models/crm.py`.

## Entity-relationship (logical)

```mermaid
erDiagram
  organizations ||--o{ users : has
  organizations ||--o{ companies : scopes
  organizations ||--o{ contacts : scopes
  organizations ||--o{ leads : scopes
  organizations ||--o{ deals : scopes
  organizations ||--o{ pipelines : scopes
  organizations ||--o{ pipeline_stages : scopes
  organizations ||--o{ activities : scopes
  organizations ||--o{ tasks : scopes
  organizations ||--o{ tags : scopes
  organizations ||--o{ lead_sources : scopes
  organizations ||--o{ audit_events : scopes
  organizations ||--o{ saved_views : scopes
  organizations ||--o{ connector_api_keys : scopes

  companies ||--o{ contacts : company_id
  companies ||--o{ leads : company_id
  companies ||--o{ deals : company_id

  contacts ||--o{ leads : contact_id
  users ||--o{ contacts : owner_user_id
  users ||--o{ leads : owner_user_id
  users ||--o{ deals : owner_user_id
  users ||--o{ tasks : assignee_user_id
  users ||--o{ activities : actor_user_id
  users ||--o{ saved_views : owner_user_id
  users ||--o{ audit_events : actor_user_id
  users ||--o{ connector_api_keys : created_by_user_id

  lead_sources ||--o{ leads : source_id
  leads }o--o{ tags : lead_tags

  pipelines ||--o{ pipeline_stages : pipeline_id
  pipelines ||--o{ deals : pipeline_id
  pipeline_stages ||--o{ deals : stage_id

  leads ||--o{ activities : lead_id
  deals ||--o{ activities : deal_id
  contacts ||--o{ activities : contact_id
  companies ||--o{ activities : company_id

  leads ||--o{ tasks : lead_id
  deals ||--o{ tasks : deal_id
  contacts ||--o{ tasks : contact_id
```

## Table notes (from models)

### Identity

| Table | Notable columns / constraints |
|-------|-------------------------------|
| `organizations` | `slug` unique; `is_active` |
| `users` | Unique `(organization_id, email)`; `role` string enum; `password_hash` |

### Directory

| Table | Notable |
|-------|---------|
| `companies` | `archived`; optional domain/industry |
| `contacts` | Indexed `email`, `phone`; optional `company_id`, `owner_user_id`; `archived` |

### Pipeline CRM

| Table | Notable |
|-------|---------|
| `pipelines` | Unique `(organization_id, name)`; `is_default` |
| `pipeline_stages` | Unique `(pipeline_id, name)`; `position`, `probability`, `is_won`, `is_lost` |
| `leads` | `status` (`LeadStatus`); optional company/contact/source/owner; `archived`; M2M tags via `lead_tags` |
| `deals` | `amount Numeric(14,2)`, `currency`, `probability`, `expected_close_date`, `won_reason`/`lost_reason`; **no `lead_id`** |
| `lead_sources` | Unique `(organization_id, name)` |
| `tags` | Unique `(organization_id, name)`; `color` |

### Activity & tasks

| Table | Notable |
|-------|---------|
| `activities` | `activity_type`, `subject`, `body`, `occurred_at`; optional lead/deal/contact/company |
| `tasks` | `priority`, `status`, `due_at`, `completed_at`; assignee + created_by |

### M6 / M7 ops

| Table | Notable |
|-------|---------|
| `saved_views` | Unique `(org, owner, entity_type, name)`; `filters_json`, `sort` |
| `connector_api_keys` | `key_prefix`, `key_hash` (PBKDF2), `scopes`, `revoked_at` |
| `audit_events` | `entity_type`, `entity_id`, `action`, `summary`, `details_json` |

## Soft delete / archive

Contacts, companies, leads, deals use `archived: bool` — preferred over hard delete. Merge archives secondary contact; seed intentionally includes duplicate email/phone pairs for demos.

## Important design choices

1. **Lead ≠ Deal link:** Deals do not FK to leads. Source conversion reports are **lead-centric** (`MVP_SPEC.md` assumption).  
2. **Stage truth:** Won/Lost derived from `pipeline_stages.is_won` / `is_lost`, not a deal status enum.  
3. **Money as Decimal:** `Numeric(14,2)` serialized as strings in API schemas for precision.  
4. **Org cascade:** `OrgScopedMixin.organization_id` → `ON DELETE CASCADE` from organizations.  
5. **Deal FKs RESTRICT** on pipeline/stage deletes so stages cannot disappear under open deals.

## Migrations

| Revision | Purpose |
|----------|---------|
| `980f2171a961` | M1 initial CRM schema |
| `20261127_0002_m6_...` | Saved views + connector API keys |

Apply: `alembic upgrade head` from `backend/`.

## Indexes (representative)

Common indexes on FKs and lookup fields: `organization_id`, `owner_user_id`, `email`, `phone`, `pipeline_id`, `stage_id`, deal/lead/contact FKs on activities/tasks — defined via `mapped_column(..., index=True)` in models.
