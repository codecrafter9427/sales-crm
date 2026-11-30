"""CSV import/export helpers for contacts and leads."""

from __future__ import annotations

import csv
import io
from typing import Any
from uuid import UUID

# Soft cap for pilot imports (2 MiB) — avoids unbounded memory reads.
CSV_MAX_BYTES = 2 * 1024 * 1024

CONTACT_EXPORT_FIELDS = [
    "id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "title",
    "company_id",
    "notes",
    "archived",
]

CONTACT_IMPORT_FIELDS = ["first_name", "last_name", "email", "phone", "title", "notes"]

LEAD_EXPORT_FIELDS = [
    "id",
    "title",
    "status",
    "notes",
    "company_id",
    "contact_id",
    "source_id",
    "owner_user_id",
    "archived",
]

LEAD_IMPORT_FIELDS = ["title", "status", "notes"]


def rows_to_csv(fieldnames: list[str], rows: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: "" if row.get(k) is None else row.get(k) for k in fieldnames})
    return buf.getvalue()


def parse_csv(content: str | bytes) -> list[dict[str, str]]:
    if isinstance(content, bytes):
        text = content.decode("utf-8-sig")
    else:
        text = content.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return []
    rows: list[dict[str, str]] = []
    for raw in reader:
        cleaned = {
            (k or "").strip().lower(): (v or "").strip()
            for k, v in raw.items()
            if k is not None
        }
        if any(cleaned.values()):
            rows.append(cleaned)
    return rows


def optional_uuid(value: str | None) -> UUID | None:
    if not value:
        return None
    return UUID(value)
