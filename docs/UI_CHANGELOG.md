# Sales CRM — UI Changelog (Phase 2)

Visual/UX modernization only. API contracts, routes, and workflows unchanged. No store publish. No commit.

## Design system

- **Direction:** Light “sales workspace” — cool canvas `#F4F7F8`, white surfaces, ink `#142028`, teal accent `#0F8F86`, amber priority `#C47B16`.
- **Typography (web):** Fraunces (display) + Source Sans 3 (UI) retained.
- **Avoided:** Dark glass dashboard, AI-purple, heavy gradients/backdrop blur, pill-heavy chrome.

## Web (`web/`)

| File | Change |
|------|--------|
| `src/app/globals.css` | Full token + component restyle (shell, kanban, inbox, timeline, stats, tables, login) |
| `src/app/layout.tsx` | Metadata description refresh |
| `src/app/login/page.tsx` | Brand-first login (Sales CRM hero + short support line) |
| `src/components/AppNav.tsx` | Grouped Focus / Pipeline / Directory / Insights nav |
| `src/app/(app)/page.tsx` | Dashboard copy + brand headline |
| `src/app/(app)/inbox/page.tsx` | Why callout, kind badge classes, clearer toolbar |
| `src/app/(app)/pipeline/page.tsx` | Total chips; won/lost column accent classes |

Other CRM pages inherit the new tokens via existing class names (contacts, leads, deals, tasks, reports, audit, duplicates).

## Flutter (`mobile/`)

| File | Change |
|------|--------|
| `lib/theme/app_theme.dart` | **New** — shared light ColorScheme / component themes |
| `lib/main.dart` | Uses `buildSalesCrmTheme()` |
| `lib/screens/home_shell.dart` | Status text polish |
| `lib/screens/today_tasks_screen.dart` | Priority chips, overdue affordance |
| `lib/screens/pipeline_summary_screen.dart` | Total chips, stage rails, bordered deal cards |
| `lib/screens/leads_screen.dart` | Form panel + status chips |
| `lib/screens/deal_detail_screen.dart` | Amount panel + timeline rail styling (keys preserved) |
| `lib/widgets/stub_banner.dart` | Border card + Coming Soon chip |

## Docs

| File | Change |
|------|--------|
| `docs/UI_REDESIGN_PLAN.md` | Phase 2 plan |
| `docs/UI_CHANGELOG.md` | This file |

## Validation results

| Check | Result |
|-------|--------|
| `web` typecheck | Pass |
| `web` lint | Pass (existing `@next/next/no-page-custom-font` warning on Google Fonts link) |
| `web` `npm run build` | Pass (14 static routes) |
| `backend` `pytest -q` | **56 passed** |
| `mobile` `flutter test` | **4 passed** |
| `mobile` `flutter analyze` | Exit 1 — **info-only** deprecations (see debt); **0 errors** after `CardThemeData` fix |

## Remaining UI debt

- Next.js Google Fonts via `<link>` still triggers `no-page-custom-font` (pre-existing pattern).
- Flutter stable/pre tips: `material.dart` → `material_ui` infos; `DropdownButtonFormField.value` deprecation infos (controlled stage/activity dropdowns intentionally keep `value` for live updates).
- Web list pages (contacts/leads/deals/reports) were not individually rewritten — they consume global tokens; denser table polish can go further later.
- No dark-mode toggle (intentionally light-first).
- Mobile still uses system UI font stack (`Segoe UI` preference); optional `google_fonts` parity with web not added.
