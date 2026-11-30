# Sales CRM — Project Walkthrough Scripts

Use with the running stack (Postgres `:5433`, API `:8002`, web `:3002`). Credentials: `demo@salescrm.local` / `demo`.

---

## 2-minute pitch

> Sales CRM is a portfolio multi-tenant CRM at **0.7.0-m7**: Next.js, FastAPI, Postgres, and optional Flutter.  
> Reps manage contacts, leads, and a configurable pipeline; managers get source conversion and won/lost reports.  
> The differentiator is a **Next-best-action Inbox** — rules rank overdue tasks, stale deals, and leads without a next step, each with an explainable **why**, and tasks are never auto-created by AI.  
> AI drafts and briefs go through an `AIProvider` with a free deterministic demo backend and optional local Ollama; follow-ups never auto-send.  
> Milestone 7 hardens **Sales Rep ownership**, **audit history**, structured request IDs, and ops docs — suitable for controlled pilots, not claimed as GA or security-certified.

---

## 10-minute demo script

### 0:00–1:00 — Setup & health

- Mention Docker Postgres on **5433**, API **8002**, web **3002**.  
- Open `http://localhost:8002/health` → `version: 0.7.0-m7`.  
- Open `/docs` briefly to show OpenAPI surface.  
- Login on web as admin.

### 1:00–2:30 — Dashboard & Inbox

- Dashboard shows open pipeline $, tasks, won total, next-action count.  
- Inbox: point at a **Why** reason (overdue / stale / no next step).  
- Create task from an item → appears under Tasks.  
- Say: ranking is rules-first in `ai/inbox.py`, not LLM roulette.

### 2:30–4:00 — Contacts, timeline, duplicates

- Contacts list → select contact → chronological activity timeline; add a note.  
- Duplicates page: seeded email/phone groups → merge with confirm → secondary **archived**, not hard-deleted.  
- Optional: CSV export download.

### 4:00–5:30 — Leads + AI (draft only)

- Open a lead → **Lead brief** (DemoAI / labeled provider).  
- **Draft message** → edit/copy; emphasize **never emailed**.  
- Mention Sales Rep would only see owned leads.

### 5:30–7:00 — Pipeline Won/Lost

- Pipeline board columns + totals.  
- Move mid-stage without modal.  
- Move to Won/Lost → confirmation required (`confirm_won_lost`).  
- Say audit writes `stage_change` (`services/audit.py`); show **Audit** page.

### 7:00–8:30 — Reports, saved views, Insights

- Reports: stage share, source conversion bars, won/lost reasons, CSV slice.  
- Leads: save/apply a filter view.  
- Optionally: mint connector key (admin) or call Insights `/summary` with Bearer — **HTTP only**, no shared DB.

### 8:30–9:30 — Mobile (if Flutter available)

- Emulator with `API_BASE_URL=http://10.0.2.2:8002`.  
- Pipeline → deal → stage / activity / follow-up → Today tab.  
- Note Coming Soon: OCR, offline, reminders.

### 9:30–10:00 — Close with honesty

- Demo JWT / localStorage; rate limits in-process; no MFA.  
- M7 = ownership + audit + ops readiness for pilots.  
- Offer deeper dive: request path, ER diagram, or Flutter `ApiClient`.

---

## Talking points if interrupted

| Question | Point to |
|----------|----------|
| Security? | Org claim, ownership 404s, production env guards, hashed connector keys — still not certified |
| AI hype? | Provider interface + demo default + rules Inbox |
| Scale? | Portfolio MVP; single-worker rate limit; Alembic + backup docs |
| Mobile parity? | Intentional thin client for field deal workflow |

---

## Prep checklist before the interview

- [ ] `docker compose up -d`  
- [ ] `alembic upgrade head && python -m scripts.seed`  
- [ ] API + web running  
- [ ] Know one failing case: cross-tenant 404, Won/Lost without confirm, rep blocked on others’ deal  
- [ ] Skim `docs/interview-preparation/SYSTEM_ARCHITECTURE.md` Mermaid once
