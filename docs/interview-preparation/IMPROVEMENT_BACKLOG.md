# Sales CRM — Improvement Backlog

Items below come from product docs and code gaps observed during Phase 1 extraction. **Do not invent** features beyond these themes.

## Explicit post-M7 backlog (MVP_SPEC / README / mobile README)

| Item | Notes |
|------|--------|
| Business card camera + on-device OCR | Free/local OCR; human review before save |
| Offline lead/note drafts + sync state | Flutter currently online-only |
| In-app reminders without paid push | Coming Soon on mobile |
| Contact/company profile edit on mobile | Web has fuller directory UX |
| Distributed rate limiting | Login/connector limits are process-local |
| Revocable refresh tokens | Today: re-issue from still-valid access JWT only |
| Full identity | Invite, email verify, password reset, MFA — out of M7 |

## Auth / security hardening (documented risks)

From `docs/AUTH_PROVISIONING.md` and README known limitations:

- Replace demo JWT for any real pilot (`ALLOW_DEMO_LOGIN=false` + hashed user provisioning).
- Move web token out of long-lived `localStorage` if threat model requires (httpOnly cookie / BFF) — **not implemented**.
- Add reverse-proxy rate limits for multi-worker deploys.
- Secret rotation runbooks beyond placeholder env.

## Domain / data model

- Optional `lead_id` (or conversion event) on deals to unify revenue attribution with lead sources.
- Hard-delete / retention policy for GDPR-style erasure (today: archive-first).
- Stronger uniqueness constraints on contact email per org (duplicates are intentional + merge workflow).

## AI / Inbox

- Optional enrichment of Inbox copy via Ollama without changing rules ranking (partially stubbed by provider ping labeling).
- Configurable stale thresholds per org (today: request `options.stale_days` only).
- Avoid N+1 activity lookups in `collect_stale_deals` at larger scale (current code queries last activity per deal).

## Platform / DX

- Align `DEMO.md` health checklist line still citing `0.6.0-m6` with `0.7.0-m7`.
- Monorepo CI wrapper if product stays nested under BusinessAI-Portfolio.
- Web E2E tests (none today beyond typecheck/lint).
- Mobile secure token storage + refresh handling.
- Do not store-publish Android build without signing/approval process.

## Ops

- Expand monitoring beyond access logs + health/ready (metrics/alerts).
- Document multi-instance session implications (stateless JWT OK; rate limit not).
- Automated backup schedule referencing `docs/BACKUP.md`.

## Explicit non-goals (for interview honesty)

- Paid cloud LLM or paid email sending as product requirements.
- Shared database with Business Insights.
- Claiming security certification or GA.

## Suggested prioritization for “what’s next?” answers

1. **Identity + refresh revocation** — unblock serious pilots.  
2. **Distributed rate limit / proxy** — ops safety.  
3. **Mobile offline drafts** — field differentiation.  
4. **Lead↔deal linkage** — reporting accuracy.  
5. **OCR** — nice-to-have capture UX.
