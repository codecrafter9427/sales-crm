# Sales CRM — Milestone 4 demo checklist

Scripted walkthrough for reviewers. Use fictional demo data only.

## Prerequisites

1. Docker Desktop running
2. From `products/sales-crm`: `cp .env.example .env` (if needed)
3. `docker compose up -d`
4. Backend:

```bash
cd backend
# activate venv
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload --port 8002
```

5. Web:

```bash
cd web
npm install
npm run dev
```

6. Open `http://localhost:3002` — sign in as `demo@salescrm.local` / `demo`.

Optional Flutter (SDK required on machine; skip if missing): see `mobile/README.md`.

---

## Checklist

### A. Dashboard & Inbox

- [ ] Dashboard shows open pipeline $, open tasks, won total, next-action count (not “—” after load)
- [ ] Inbox lists prioritized items with a **Why** reason
- [ ] Create task from an Inbox item → appears under Tasks

### B. Contacts / timeline / CSV

- [ ] Contacts list loads; empty search that matches nothing shows empty state
- [ ] Select a contact → chronological activity timeline (or empty message)
- [ ] Add a note → appears at the correct end of the timeline
- [ ] **Export CSV** downloads `contacts.csv`
- [ ] **Import CSV** with header `first_name,last_name,email,phone,title,notes` creates a row

### C. Duplicate review / merge (never auto-delete)

- [ ] Open **Duplicates** — seeded groups exist (email match for Ava Hart; phone match for Noah Brooks)
- [ ] Choose **Keep this · merge …** → confirm modal explains archive (not delete)
- [ ] After merge: secondary is archived; primary retained; notice shows reassigned counts
- [ ] Secondary still GET-able via API as `archived: true` (not hard-deleted)

### D. Leads AI + CSV

- [ ] Create or select a lead → **Lead brief** shows labeled AI summary
- [ ] **Draft message** → edit/copy; nothing is emailed
- [ ] Export / import leads CSV works

### E. Pipeline Won/Lost confirmation

- [ ] Pipeline board shows stage columns and totals
- [ ] Move a deal to a mid stage without modal
- [ ] Move a deal to **Won** or **Lost** → confirmation modal required
- [ ] Confirm updates won/lost totals on the board

### F. Sales reports

- [ ] Reports page shows stage conversion table (counts, amounts, share %)
- [ ] Pipeline by owner table shows open / won / lost per owner

### G. Mobile (optional if Flutter installed)

- [ ] App signs in as demo user against API
- [ ] Today tab shows live open tasks
- [ ] Pipeline tab shows live stage counts
- [ ] Leads tab: create lead → appears on web Leads within refresh

### H. Quality gates

```bash
cd backend && pytest -q
cd web && npm run typecheck && npm run lint
```

- [ ] pytest green
- [ ] typecheck green
- [ ] lint green (or only documented Next eslint config warnings)

---

## Known demo gaps

- Saved views not implemented
- Source conversion / won-lost reason deep reports not separate charts
- Flutter OCR, offline drafts, and in-app reminders remain Coming Soon
- No paid email sending or paid LLM required
