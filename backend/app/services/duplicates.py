"""Contact duplicate detection helpers — never auto-delete."""

from __future__ import annotations

import re
from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Contact


def normalize_email(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def normalize_phone(value: str | None) -> str | None:
    if not value:
        return None
    digits = re.sub(r"\D+", "", value)
    # Keep last 10 digits when longer (common US formatting)
    if len(digits) > 10:
        digits = digits[-10:]
    return digits or None


def find_duplicate_groups(
    db: Session,
    organization_id: UUID,
    *,
    owner_user_id: UUID | None = None,
) -> list[tuple[str, str, list[Contact]]]:
    """Return (match_on, match_value, contacts) groups with 2+ members."""
    filters = [
        Contact.organization_id == organization_id,
        Contact.archived.is_(False),
    ]
    if owner_user_id is not None:
        filters.append(Contact.owner_user_id == owner_user_id)

    contacts = list(db.scalars(select(Contact).where(*filters)).all())

    by_email: dict[str, list[Contact]] = defaultdict(list)
    by_phone: dict[str, list[Contact]] = defaultdict(list)

    for contact in contacts:
        email_key = normalize_email(contact.email)
        if email_key:
            by_email[email_key].append(contact)
        phone_key = normalize_phone(contact.phone)
        if phone_key:
            by_phone[phone_key].append(contact)

    groups: list[tuple[str, str, list[Contact]]] = []
    seen_pairs: set[frozenset[UUID]] = set()

    for key, members in by_email.items():
        if len(members) < 2:
            continue
        ids = frozenset(c.id for c in members)
        if ids in seen_pairs:
            continue
        seen_pairs.add(ids)
        groups.append(("email", key, members))

    for key, members in by_phone.items():
        if len(members) < 2:
            continue
        ids = frozenset(c.id for c in members)
        # Skip if already reported as an email group with same membership
        if ids in seen_pairs:
            continue
        seen_pairs.add(ids)
        groups.append(("phone", key, members))

    groups.sort(key=lambda g: (-len(g[2]), g[0], g[1]))
    return groups
