# Data protection drafts (M7) — not legal advice

These are **operational checklists** for controlled pilots. They do **not** claim GDPR/CCPA compliance or legal certification. Have counsel review before commercial launch.

## Export

- Per-entity CSV: contacts/leads + report slices via API.
- Full org dump (JSON): `python -m scripts.export_org --org-slug <slug> --out export.json`  
  (Admin-operated; includes companies, contacts, leads, deals, activities, tasks, audit events.)

## Deletion / erasure (draft)

1. Soft-delete (archive) preferred for contacts/leads/deals.
2. Hard erase of a pilot org: backup first, then delete the organization row (CASCADE) or restore empty DB.
3. Subject access / erasure requests: export → review → archive or hard-delete with documented approval — **manual** until automation exists.

## Retention (draft)

| Data | Suggested pilot retention |
|------|---------------------------|
| Active CRM records | Life of pilot + 30 days |
| Audit events | Pilot duration + 90 days |
| Backups | Rolling 14–30 days |
| Demo seed data | Wipe anytime via seed (demo slugs only) |

## Backup schedule (recommendation)

- Daily `pg_dump` for staging/pilot ([BACKUP.md](./BACKUP.md)).
- Verify restore monthly on a disposable instance.
- Store dumps outside the app repo; encrypt at rest if the host allows.

## Privacy / terms checklist (draft — needs legal)

- [ ] Privacy policy describing CRM data categories (contacts, notes, emails/phones)
- [ ] Terms of use / acceptable use (no unlawful scraping, no shared credentials)
- [ ] Subprocessor list (hosting, email if any)
- [ ] Support contact and issue-reporting channel
- [ ] Known limitations document (demo auth history, AI drafts never auto-sent, etc.)
- [ ] Data processing agreement if selling B2B

## Support / issues (pilot)

1. Customer emails a designated support contact.
2. Include org name, approximate time, and `X-Request-ID` if available.
3. Operator reproduces on staging with fictional data when possible.
4. Log outcome; restore from backup only with customer acknowledgment if data loss risk.

## Logging rule

Do **not** log passwords, tokens, raw notes, or full CSV bodies. Access logs record method/path/status/`request_id` only.
