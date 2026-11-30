# Sales CRM Mobile (Flutter)

API-backed Flutter app for **Milestone 5**: today’s open tasks, interactive pipeline deal workflow (stage update, activity, follow-up task), and lead create/list. Shares the same FastAPI backend as the web app.

## Flutter SDK requirement

Device/emulator runs need a local **Flutter SDK** (Dart SDK `>=3.3.0 <4.0.0` per `pubspec.yaml`).

- Install: https://docs.flutter.dev/get-started/install
- Verify: `flutter doctor`
- This product does **not** block CI or web/backend demos if Flutter is missing.

## Run

```bash
# Backend must be up on :8002 (see product README)
cd products/sales-crm/mobile
flutter pub get

# Android emulator → host loopback is 10.0.2.2
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8002

# iOS simulator / desktop → localhost
flutter run --dart-define=API_BASE_URL=http://127.0.0.1:8002
```

Demo login is automatic (`demo@salescrm.local` / `demo`) when the API is reachable.

## What works (M5)

- Open tasks from `GET /api/v1/tasks` (Today tab refreshes when you return to it)
- Pipeline board from `GET /api/v1/pipelines/{id}/board` with deals listed per stage
- **Deal detail:** change stage via `PATCH /api/v1/deals/{id}/stage` (Won/Lost confirmation required)
- **Record activity** on a deal via `POST /api/v1/activities`
- **Create follow-up task** on a deal via `POST /api/v1/tasks` (appears under Today)
- Create lead via `POST /api/v1/leads` (appears on web)

## Tests

```bash
cd products/sales-crm/mobile
flutter test
```

## Release notes (M7 hardening — do not store-publish without approval)

- `INTERNET` permission in main manifest
- Application ID `com.businessai.salescrm` (not `com.example…`)
- Release signing via `SALESCRM_STORE_*` env vars; falls back to debug for local only
- Clearer network / session-expiry error messages in the API client
- Version `0.7.0+7`

## Coming Soon (backlog)

- Contact/company profile edit
- Business card camera + free on-device OCR (review before save)
- Offline lead/note drafts with sync state
- In-app reminders without paid push
