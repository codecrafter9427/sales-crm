# Sales CRM — Interview Questions and Answers

Answers are grounded in this repo at **0.7.0-m7**. Prefer citing modules when speaking aloud.

---

### Product & scope

**1. What problem does Sales CRM solve?**  
Lightweight org-scoped CRM for small service/B2B teams: contacts, companies, leads, deals, pipeline, tasks/activities, plus a Next-best-action Inbox — without enterprise CRM cost or paid AI.

**2. What is the product differentiator?**  
Next-best-action Inbox: overdue tasks, stale deals, leads without next step — each with an explainable reason and a create-task action (`ai/inbox.py` + `POST /ai/next-actions`).

**3. What milestone/version are you on?**  
Milestone 7 complete; health reports `0.7.0-m7` from `app.core.version`.

**4. Is this production-ready / GA?**  
Hardened for controlled pilots (authz, audit, ops docs, CI) but **not** security-certified or generally available. Demo JWT is local-only.

**5. Who are the personas/roles?**  
Admin, Sales Manager, Sales Rep — `UserRole` in `models/enums.py`; seeded users in README.

---

### Architecture

**6. Describe the stack.**  
Next.js+TS web (`:3002`), FastAPI+SQLAlchemy+Alembic API (`:8002`), PostgreSQL (`:5433`), Flutter mobile, optional Ollama.

**7. How do clients talk to the API?**  
REST JSON under `/api/v1` with Bearer JWT. Web: `web/src/lib/api.ts`. Mobile: `ApiClient` in `mobile/lib/services/api_client.dart`.

**8. How is multi-tenancy enforced?**  
Every business row has `organization_id`. JWT includes `org_id`. `get_current_user` verifies user org matches token; queries filter by org; mismatches → 404.

**9. Why return 404 instead of 403 for other tenants’ records?**  
Avoid leaking existence of foreign resources (`assert_same_org` in `deps.py`).

**10. How does Business Insights integrate?**  
Read-only HTTP connector `/api/v1/connectors/insights/v1/*` — no shared DB. Auth: hashed connector keys, env token, or admin/manager JWT (`connector_auth.py`).

**11. What ports matter in a demo?**  
Postgres 5433, API 8002, web 3002; Ollama 11434 if used; Android emulator reaches host via `10.0.2.2`.

**12. Where is request correlation handled?**  
`CorrelationIdMiddleware` sets/propagates `X-Request-ID` and logs access lines without secrets.

---

### Auth & security

**13. How does login work?**  
`POST /api/v1/auth/demo-login` verifies PBKDF2 password hash, issues HS256 JWT (`security.py` / `auth.py`).

**14. What’s in the JWT?**  
`sub`, `org_id`, `email`, `role`, `exp`, `iat`.

**15. How are passwords hashed?**  
`pbkdf2_sha256` with 120_000 iterations, random salt, `secrets.compare_digest` on verify.

**16. What production guards exist?**  
If `APP_ENV=production`, refuse weak `SECRET_KEY`, `DEBUG=true`, or `ALLOW_DEMO_LOGIN=true` at startup.

**17. How does token refresh work?**  
`POST /auth/refresh` requires a still-valid access JWT and issues a new one — **not** a separate revocable refresh token.

**18. How is login abuse limited?**  
In-process rate limit keyed by IP+email (`login_rate_limit` / window settings).

**19. Where does the web store the session?**  
`localStorage` keys `salescrm_demo_token` / `salescrm_demo_email` (`lib/auth.ts`).

**20. How are Sales Reps restricted (M7)?**  
List filters by owner/assignee; mutate paths call `assert_owner_access`; cannot reassign deal ownership; activity/task lead/deal refs use org helpers with ownership.

**21. How are connector API keys stored?**  
Raw `scrm_…` secret shown once; DB stores prefix + PBKDF2 hash; revoke sets `revoked_at`.

---

### Backend / API

**22. Walk a deal stage update end-to-end.**  
Bearer → `get_current_user` → load deal → org + owner checks → `get_org_stage` → require `confirm_won_lost` if won/lost → update probability/reasons → `write_audit(stage_change)` → commit → `DealOut`.

**23. How are errors shaped?**  
`{error:{code,message,details}}` via `ApiError` / validation handler.

**24. How is pagination done?**  
Query `page`, `page_size` (capped, e.g. ≤100) with `total` in list responses.

**25. What happens on DELETE deal/contact?**  
Soft archive (`archived=true`) + audit where implemented — not hard delete.

**26. How do activities stay chronological?**  
`chronological=true` orders `occurred_at` ascending (timeline).

**27. Where are shared org lookups?**  
`api/v1/org_helpers.py` — `get_org_lead`, `get_org_deal`, etc.

**28. How do saved views work?**  
User-owned rows in `saved_views` with `filters_json`; unique per org/owner/entity/name; web apply on leads/deals pages.

**29. How is CSV import/export implemented?**  
Contacts/leads endpoints + `services/csv_io.py`; multipart upload on import.

---

### Database

**30. Why UUID primary keys?**  
Stable external IDs for API/clients; default `uuid.uuid4` in models.

**31. What is `OrgScopedMixin`?**  
Adds indexed `organization_id` FK to `organizations` with CASCADE.

**32. How are pipelines modeled?**  
`pipelines` → ordered `pipeline_stages` with `is_won`/`is_lost`/`probability`; deals point to pipeline+stage with RESTRICT on delete.

**33. Why no `lead_id` on deals?**  
Schema choice: source conversion is lead-centric; deals can exist without formal lead conversion FK (`MVP_SPEC` assumption).

**34. How are lead tags stored?**  
Association table `lead_tags` M2M between `leads` and `tags`.

**35. What is in `audit_events`?**  
Actor, entity_type/id, action, summary, optional `details_json`, org scope; listed via `GET /audit`.

---

### AI / Inbox

**36. What is AIProvider?**  
Abstract interface for lead_brief, follow_up_draft, next_actions with structured `AIResponse`.

**37. What is the default AI backend?**  
`DemoAIProvider` — deterministic, offline, no model call.

**38. What if Ollama is down?**  
`OllamaAIProvider` falls back to demo and labels `demo-fallback` / `ollama-fallback`.

**39. Does AI send email?**  
No. Follow-up endpoint forces `auto_sent: false` and `requires_confirmation: true`.

**40. Who ranks the Inbox — the LLM or rules?**  
Rules in `build_next_actions`; API overwrites provider items with rules output.

**41. What makes a deal “stale”?**  
Open stage (not won/lost), last activity or `updated_at` older than `stale_days` (default 14).

**42. How do you explain an Inbox item in an interview?**  
Show `reason` string builders: overdue days, inactivity days, or “no open task/follow-up”.

---

### Web

**43. How is the web app structured?**  
Next.js App Router: `login` + `(app)` group with sidebar `AppNav` routes including Audit (M7).

**44. How does the dashboard get data?**  
Client fetch helpers in `lib/api.ts` against FastAPI (not Next Route Handlers for CRM data).

**45. How are duplicates handled on web?**  
`/duplicates` page calls `/contacts/duplicates` and `/contacts/merge`; merge archives secondary.

---

### Mobile / Flutter / Android

**46. Is the mobile app native Android or Flutter?**  
Flutter; Android is the primary target (default API URL `10.0.2.2:8002`, INTERNET permission, applicationId `com.businessai.salescrm`).

**47. What can a rep do on mobile without web?**  
Today tasks, pipeline/deal stage, log activity, create follow-up task, create/list leads (M5).

**48. How does mobile authenticate?**  
`HomeShell` auto `demoLogin` on start; token kept on `ApiClient` in memory.

**49. How is Won/Lost handled on mobile?**  
Confirmation dialog collecting reason; `updateDealStage(..., confirmWonLost: true)` — tested with `FakeApiClient`.

**50. What mobile features are Coming Soon?**  
OCR business cards, offline drafts, in-app reminders, contact/company profile edit.

**51. Does Flutter block CI if missing locally?**  
Product demos don’t require Flutter; CI has a dedicated Flutter job when the workflow runs with Flutter action.

---

### Reports & Insights

**52. What does the sales report include?**  
Stage conversion, pipeline by owner, source conversion, won/lost reasons, totals (`reports.py` + `report_calcs.py`).

**53. Why unit-test `report_calcs` separately?**  
Pure functions — rates/grouping without DB; safer CSV/chart math.

**54. What does Insights `summary` expose?**  
Org-scoped aggregates (open/won/lost, overdue tasks, etc.) with `api_version: insights.v1` — amounts as decimal strings, rates 0–1.

---

### Testing & ops

**55. How do you prove tenant isolation in tests?**  
Admin vs `other@salescrm.local` tokens; cross-org GET returns not found (`test_health_auth_tenant.py`).

**56. How do you prove Sales Rep authz?**  
`test_m7_authz_audit.py` — rep cannot PATCH/stage/archive others’ deals/leads; audit written on updates.

**57. What is the deploy/migrate story?**  
Backup → set env → alembic upgrade → uvicorn → next build/start — `docs/DEPLOY.md`; seed only wipes demo slugs.

**58. How would you debug a failed request in pilot?**  
Capture `X-Request-ID`, check `/health` and `/health/ready`, review access logs, restore from `docs/BACKUP.md` if needed.

---

### Tradeoffs & judgment

**59. Why not Redis for rate limiting?**  
Keep free/local stack simple; document proxy/single-worker for pilots.

**60. Why not hard-delete on merge?**  
Preserve auditability and avoid silent data loss; secondary remains GET-able as archived.

**61. If you had two more weeks, what would you build first?**  
Pick from documented backlog: distributed rate limits / revocable refresh, identity invites, or mobile OCR/offline — not invented scope.

**62. How would you explain “AI” without overselling?**  
“Rules-first prioritization with an optional local model for drafting/summaries; demo provider ensures demos never depend on paid APIs.”
