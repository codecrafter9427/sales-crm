# Sales CRM — UI Redesign Plan (Phase 2)

**Scope:** Visual/UX modernization of web (Next.js) + Flutter mobile.  
**Constraints:** Preserve all API behavior and page workflows. No interview-doc regen. No commit/push. No paid APIs.

## Current state (inspection)

| Surface | Today |
|---------|--------|
| Web | Dark teal glass UI (`globals.css`), Fraunces + Source Sans 3, pill buttons, soft nav |
| Pages | Dashboard, Inbox, Contacts, Duplicates, Leads, Deals, Pipeline Kanban, Tasks, Reports, Audit, Login |
| Mobile | Material 3 light seed teal, Roboto, basic Cards/ListTiles, StubBanner |
| Shared | Functionality solid; visual language reads as generic dark dashboard + heavy glass |

## Design direction — “Sales workspace”

**Voice:** Clear, energetic, operational — pipeline and next actions first, not “AI product” chrome.

**Palette (light):**

| Token | Role |
|-------|------|
| Canvas `#F4F7F8` | Cool workspace background |
| Surface `#FFFFFF` | Panels / cards |
| Ink `#142028` | Primary text |
| Muted `#5A6F7A` | Secondary |
| Accent `#0F8F86` | Teal — actions, active nav, timeline rail |
| Accent soft | Translucent teal washes |
| Priority / warn `#C47B16` | Overdue / high priority |
| Danger `#C23B3B` | Errors / lost |
| Border `#D5DEE3` | Hairline structure |

**Typography:** Keep **Fraunces** (display) + **Source Sans 3** (UI) — distinctive, not Inter/Roboto stacks on web. Flutter: Material theme aligned to same colors; avoid purple seed.

**Avoid:** AI-purple gradients, heavy glass/`backdrop-filter`, multi-layer shadows, dark-mode default, rounded-full pill overload, emoji decoration.

## Principles by surface

1. **Pipeline / Kanban** — clearer column headers, deal cards scannable (name, amount, stage control).  
2. **Inbox** — “Why” reason as a distinct callout; kind + priority badges; primary CTA “Create task”.  
3. **Timeline** — stronger left rail + type label hierarchy.  
4. **Lists (leads/deals/contacts)** — denser tables, quieter chrome, clearer selected row.  
5. **Login** — brand-forward hero: product name dominant, short support line, single form.  
6. **Mobile** — same light teal system; stage totals as compact chips; deal detail sections labeled.

## Implementation plan

### A. Tokens & global CSS (`web/src/app/globals.css`)

- Replace dark tokens with light sales tokens.  
- Soft linear canvas (subtle), not multi-radial glass.  
- Buttons: 10px radius rectangles (not 999px pills).  
- Strengthen `.kanban*`, `.inbox-card`, `.timeline`, `.stat`, `.deal-card`.  
- Motion: short hover/transition on nav, bar fills, cards (2–3 intentional motions).

### B. Shell & shared components

- `AppNav` — grouped labels optional; keep routes; clearer active state.  
- `layout.tsx` — metadata refresh; fonts unchanged.  
- `StateMessage` — optional class polish only.  
- Login copy: brand-first, shorter support sentence.

### C. Page-level markup (behavior unchanged)

- Dashboard: stats as metric strip; CTA group.  
- Inbox: reason callout class; kind badge variants.  
- Pipeline: column stage meta (count + $).  
- Other pages inherit CSS (no logic changes).

### D. Flutter

- `main.dart` theme: light ColorScheme from teal, refined TextTheme.  
- Shared `AppColors` / theme helpers if useful.  
- Screens: replace flat Cards with bordered surfaces; priority chips; pipeline totals row; StubBanner restyle.  
- Preserve ApiClient + workflows.

### E. Validation

- `cd web && npm run typecheck && npm run lint && npm run build`  
- `cd backend && pytest -q`  
- `cd mobile && flutter analyze && flutter test`  
- Write `docs/UI_CHANGELOG.md`

## Non-goals

- New features, routes, or API calls  
- Design-system package / Tailwind migration  
- Store publish / release signing changes  
- Regenerating `docs/interview-preparation/*`
