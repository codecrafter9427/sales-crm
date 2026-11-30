# Sales CRM — Android / Mobile Deep Dive (Flutter)

**Filename note:** This doc covers the **Flutter** app thoroughly. **Android** is the primary device/emulator target (default `API_BASE_URL` uses Android emulator loopback `10.0.2.2`). iOS simulator / desktop also work with `127.0.0.1`.

**Package:** `sales_crm_mobile` (`mobile/pubspec.yaml`)  
**Version:** `0.7.0+7`  
**SDK:** Dart `>=3.3.0 <4.0.0`  
**Dependencies:** Flutter SDK, `http ^1.2.2`, `cupertino_icons` — no state-management package, no local DB.

## Purpose (M5 preserved through M7)

API-backed field workflow:

1. Today’s open tasks  
2. Pipeline board + **deal detail** (stage, activity, follow-up task)  
3. Lead create/list  

OCR, offline drafts, and in-app reminders remain **Coming Soon** (`mobile/README.md`, `StubBanner` widget exists for future stubs).

## Android packaging (M7)

| Item | Location / value |
|------|------------------|
| `INTERNET` permission | `mobile/android/app/src/main/AndroidManifest.xml` |
| Application ID | `com.businessai.salescrm` (not `com.example…`) |
| Release signing | Env `SALESCRM_STORE_*`; falls back to debug locally |
| Flutter embedding | `flutterEmbedding=2`, `MainActivity` launcher |

Do **not** store-publish without approval (product README / mobile README).

## App structure

```
mobile/lib/
  main.dart                 # SalesCrmApp MaterialApp
  services/api_client.dart  # REST + ApiException
  screens/
    home_shell.dart         # Auth bootstrap + NavigationBar
    today_tasks_screen.dart
    pipeline_summary_screen.dart
    deal_detail_screen.dart
    leads_screen.dart
  widgets/stub_banner.dart  # Coming Soon banner helper
mobile/test/
  widget_test.dart
  deal_workflow_test.dart   # FakeApiClient + Won/Lost confirm
```

## Bootstrap & navigation

`HomeShell` (`home_shell.dart`):

1. Constructs shared `ApiClient()`.
2. `initState` → `_bootstrap()` → `demoLogin('demo@salescrm.local', 'demo')`.
3. Status string in AppBar: email on success; network / session / API error labels on failure.
4. Bottom `NavigationBar`: **Today** | **Pipeline** | **Leads**.

No separate login screen — demo auto-login when API reachable.

## ApiClient (network layer)

Class: `mobile/lib/services/api_client.dart`

| Concern | Behavior |
|---------|----------|
| Base URL | `--dart-define=API_BASE_URL=...` or default `http://10.0.2.2:8002` |
| Auth | Stores `token` after login; `Authorization: Bearer` |
| Timeout | 20s |
| Errors | `SocketException` / `TimeoutException` → `ApiException(isNetwork: true)`; HTTP 4xx/5xx parse `{error:{code,message}}`; `token_expired` → `isSessionExpired` |
| JSON | Expects map bodies; empty body → `{}` |

### Endpoints used by mobile

| Method | Path | Screen usage |
|--------|------|--------------|
| POST | `/api/v1/auth/demo-login` | HomeShell bootstrap |
| GET | `/api/v1/tasks` | Today |
| GET | `/api/v1/pipelines` | Pipeline |
| GET | `/api/v1/pipelines/{id}/board` | Pipeline + stages for detail |
| GET | `/api/v1/deals/{id}` | (available; detail often uses board deal map) |
| PATCH | `/api/v1/deals/{id}/stage` | DealDetailScreen |
| GET | `/api/v1/activities?deal_id=&chronological=` | Deal timeline |
| POST | `/api/v1/activities` | Log activity |
| POST | `/api/v1/tasks` | Follow-up from deal |
| GET/POST | `/api/v1/leads` | Leads list/create |

Mobile does **not** call AI, reports, duplicates, audit, or Insights endpoints.

## Deal workflow (core M5 path)

`DealDetailScreen` receives `deal` map + board `stages` (`stage_id`, `stage_name`, `is_won`, `is_lost`).

```mermaid
sequenceDiagram
  participant User
  participant Detail as DealDetailScreen
  participant API as ApiClient
  participant BE as FastAPI

  User->>Detail: Select stage
  alt Won or Lost
    Detail->>User: Confirm dialog + reason
    User-->>Detail: Confirm / Cancel
    Detail->>API: updateDealStage(confirmWonLost: true)
  else Mid stage
    Detail->>API: updateDealStage(confirmWonLost: false)
  end
  API->>BE: PATCH /deals/{id}/stage
  BE-->>API: DealOut
  Note over Detail: Activity form → POST /activities<br/>Follow-up → POST /tasks
```

Won/Lost without confirmation is rejected by API (`confirmation_required`) and mirrored in widget tests via `FakeApiClient`.

## Screens summary

| Screen | Responsibility |
|--------|----------------|
| `TodayTasksScreen` | Lists open tasks; refreshes when tab revisited |
| `PipelineSummaryScreen` | Default pipeline board, stage totals, navigate to deal detail |
| `DealDetailScreen` | Stage picker, activity timeline/form, follow-up task form |
| `LeadsScreen` | List + create lead (`status: new`) |

## Testing

```bash
cd mobile
flutter test
```

- `deal_workflow_test.dart`: FakeApiClient records stage/activity/task calls; asserts Won/Lost confirmation path.
- `widget_test.dart`: smoke widget coverage.
- CI job `mobile` in `.github/workflows/ci.yml` (`flutter pub get` + `flutter test`).

## Limitations (honest)

| Gap | Reality |
|-----|---------|
| Offline | None — network required |
| Token refresh | No mobile refresh call; expired JWT surfaces as session error |
| Contacts/companies | No edit UI |
| OCR / camera | Not implemented |
| Push / reminders | Not implemented |
| Secure storage | Token held in-memory on `ApiClient` only (lost on process kill; re-login on launch) |
| State management | Local `setState` only |

## Interview talking points

- Same FastAPI contract as web — mobile is a thin client.
- Android emulator networking requires `10.0.2.2`, not `localhost`.
- Won/Lost confirmation is enforced both in UI and API.
- Flutter missing must not block web/API demos (product assumption in `MVP_SPEC.md`).
