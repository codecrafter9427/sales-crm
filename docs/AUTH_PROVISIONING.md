# Auth provisioning (pilot / staging)

Demo JWT login is for local demos only. This is **not** a full identity product.

## Staging / production requirements

Set in environment (see `.env.example`):

```text
APP_ENV=production
DEBUG=false
ALLOW_DEMO_LOGIN=false
SECRET_KEY=<random ≥32 characters, not the change-me placeholder>
PASSWORD_MIN_LENGTH=8
```

With `ALLOW_DEMO_LOGIN=false`:

- `POST /api/v1/auth/demo-login` returns `403 demo_login_disabled`.
- Short passwords are rejected (no demo exemption).

The API **refuses to start** in production if these guards fail (`assert_production_safe`).

## Strong user provisioning (pilot)

Until a dedicated registration/invite flow exists:

1. Create the pilot organization and admin user in the database (SQLAlchemy script or one-off admin tool).
2. Hash passwords with `app.core.security.hash_password` (PBKDF2-SHA256, 120k iterations).
3. Use a unique org slug **other than** `acme-services` / `other-tenant` so `scripts.seed` cannot wipe them.
4. Issue access via temporary login enablement on a **dedicated staging** instance only if needed, then disable demo login again — prefer inserting hashed users directly.
5. Access tokens expire per `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60). `POST /api/v1/auth/refresh` re-issues from a still-valid access JWT (not a separate revocable refresh token).

## Roles

| Role | Notes |
|------|--------|
| Admin | Full org data; connector key mint/revoke |
| Sales Manager | Team pipeline/reports |
| Sales Rep | Own leads/deals/contacts only (enforced on read **and** mutate as of M7) |

## Remaining auth risks (document, do not claim fixed)

- No email verification, MFA, or password-reset flow.
- No refresh-token revocation list.
- Login rate limit is in-process (use a single API worker or put a reverse-proxy limit in front for pilots).
