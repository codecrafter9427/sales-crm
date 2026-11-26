# Sales CRM Mobile (Flutter)

Live-against-API shell for **Milestone 4**: today’s open tasks, pipeline board summary, and lead create/list. Shares the same FastAPI backend as the web app.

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

## What works

- Open tasks from `GET /api/v1/tasks`
- Pipeline stage counts from `GET /api/v1/pipelines/{id}/board`
- Create lead via `POST /api/v1/leads` (appears on web)

## Coming Soon

- Contact/company profile edit
- Deal stage update from mobile
- Business card camera + free on-device OCR (review before save)
- Offline lead/note drafts with sync state
- In-app reminders without paid push
