# Sales CRM — Technical Decisions and Tradeoffs

Grounded in what the repo actually chose (and what it explicitly deferred).

## 1. Demo JWT instead of full IdP

**Decision:** Seeded users + `POST /auth/demo-login` issuing HS256 access tokens; localStorage on web; in-memory token on Flutter.

**Why:** Fast portfolio demos; no paid Auth0/Cognito; exercises org claim + roles.

**Tradeoff:** Not production identity. Staging must disable demo login and provision hashed users (`docs/AUTH_PROVISIONING.md`). No MFA, invite, or password reset.

## 2. Org ID in JWT + DB filter (not client-supplied tenant)

**Decision:** Token carries `org_id`; server loads user and rejects mismatch; queries always filter `organization_id`.

**Why:** Prevents “pass any org UUID” attacks from a naive multi-tenant API.

**Tradeoff:** Users belong to one org in the model (no multi-org membership table).

## 3. 404 on unauthorized resource (not 403)

**Decision:** `assert_same_org` / Sales Rep ownership → `not_found`.

**Why:** Avoid confirming existence of another tenant’s or teammate’s records.

**Tradeoff:** Harder client debugging (“is it missing or forbidden?”) — acceptable for CRM privacy.

## 4. Archive over hard delete

**Decision:** `archived` flags; contact merge archives secondary; audit records mutations.

**Why:** Sales history retention; demo safety; merge transparency.

**Tradeoff:** Lists must filter archived; DB grows; no GDPR-style hard erase flow yet.

## 5. Rules-first Inbox + optional LLM wrap

**Decision:** `build_next_actions` owns ranking; `AIProvider.next_actions` cannot replace items; Demo/Ollama only explain/label.

**Why:** Explainability (“Why”), determinism for demos/tests, works offline without models.

**Tradeoff:** Not “smart” ML ranking; stale window is a simple day threshold.

## 6. AIProvider abstraction with Demo default

**Decision:** Interface + `DemoAIProvider` + optional `OllamaAIProvider` with fallback.

**Why:** Meet “no paid APIs” acceptance; still show a real swap point for local models.

**Tradeoff:** Demo copy can look template-y; Ollama quality varies; no cloud LLM features.

## 7. Deals without `lead_id`

**Decision:** Separate lead and deal entities; reports treat source conversion as lead-centric.

**Why:** Simpler M2 schema; many deals are created without a formal lead conversion FK.

**Tradeoff:** Cannot natively attribute deal revenue to lead source without future link or convention.

## 8. Won/Lost confirmation flag

**Decision:** API requires `confirm_won_lost=true` when target stage `is_won`/`is_lost`; UI mirrors with modal/dialog.

**Why:** Prevent accidental pipeline distortion; audit stage changes.

**Tradeoff:** Extra client complexity; clients that forget flag get 400.

## 9. PBKDF2-SHA256 in stdlib (not bcrypt/argon2)

**Decision:** `hash_password` / `verify_password` in `security.py` (120k iterations); also used to hash connector secrets.

**Why:** Zero extra native deps for portfolio setup.

**Tradeoff:** Argon2id would be more modern for password hashing; iterations are fixed in code.

## 10. In-process rate limits

**Decision:** Login and connector limits via in-memory windows (`rate_limit.py`).

**Why:** Simple demo protection without Redis.

**Tradeoff:** Per-worker only; multi-worker pilots need proxy limits (documented).

## 11. Insights over HTTP, not shared DB

**Decision:** Versioned `/connectors/insights/v1/*` with hashed keys / env token / staff JWT.

**Why:** Product boundary hygiene for Business Insights; no cross-schema coupling.

**Tradeoff:** Another auth surface to operate; eventual consistency only as fresh as each GET.

## 12. Pure report calculation module

**Decision:** `report_calcs.py` is I/O-free; API assembles inputs.

**Why:** Unit-test rates/grouping without DB; deterministic charts/CSV.

**Tradeoff:** Some duplication of “stage totals” logic vs board endpoint (kept aligned by tests).

## 13. Flutter thin client vs full feature parity

**Decision:** M5 deal workflow + leads + today; web owns duplicates/reports/AI/audit.

**Why:** Mobile value where field reps need it; Flutter SDK optional for demos.

**Tradeoff:** Two UX surfaces to maintain; mobile gaps are explicit Coming Soon.

## 14. Next.js App Router + fetch client (no React Query)

**Decision:** Client components call `lib/api.ts` with `cache: "no-store"`.

**Why:** Minimal deps; sufficient for MVP pages.

**Tradeoff:** Manual loading/error states; no shared cache invalidation layer.

## 15. Production fail-fast settings

**Decision:** Lifespan refuses insecure production config.

**Why:** Prevent accidental ship of demo login + placeholder secret.

**Tradeoff:** Operators must set env correctly before process starts (documented in DEPLOY).

## Summary line for interviews

> We optimized for a free, explainable, multi-tenant CRM demo with real authz/audit hardening — trading full identity, distributed rate limits, and ML ranking for determinism, clear tenancy, and zero paid dependencies.
