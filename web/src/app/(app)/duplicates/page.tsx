"use client";

import { useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  Contact,
  DuplicateGroup,
  listContactDuplicates,
  mergeContacts,
} from "@/lib/api";

export default function DuplicatesPage() {
  const [groups, setGroups] = useState<DuplicateGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<{
    group: DuplicateGroup;
    primary: Contact;
    secondary: Contact;
  } | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listContactDuplicates();
      setGroups(res.groups);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load duplicates");
      setLoading(false);
    });
  }, [reload]);

  function requestMerge(group: DuplicateGroup, primary: Contact, secondary: Contact) {
    setPending({ group, primary, secondary });
    setNotice(null);
  }

  async function confirmMerge() {
    if (!pending) return;
    setBusy(true);
    setError(null);
    try {
      const res = await mergeContacts({
        primary_id: pending.primary.id,
        secondary_id: pending.secondary.id,
        fill_empty_from_secondary: true,
      });
      setNotice(
        `${res.message} Reassigned: leads ${res.reassigned.leads ?? 0}, deals ${res.reassigned.deals ?? 0}, activities ${res.reassigned.activities ?? 0}, tasks ${res.reassigned.tasks ?? 0}.`,
      );
      setPending(null);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Merge failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Data quality</p>
      <h1>Duplicate contacts</h1>
      <p className="muted">
        Matches by normalized email or phone. Review each pair and merge
        explicitly — the secondary contact is archived, never hard-deleted.
      </p>
      {notice ? <p className="notice">{notice}</p> : null}
      <StateMessage
        loading={loading}
        error={error}
        empty={!loading && !error && groups.length === 0}
        emptyText="No duplicate groups found for this organization."
      >
        <div className="toolbar">
          <button type="button" className="ghost" onClick={() => reload()}>
            Refresh
          </button>
          <span className="muted">{groups.length} groups</span>
        </div>
        <div className="dup-list">
          {groups.map((group) => (
            <article
              key={`${group.match_on}:${group.match_value}`}
              className="dup-card"
            >
              <header>
                <span className="badge">{group.match_on}</span>
                <strong>{group.match_value}</strong>
                <span className="muted">{group.contacts.length} contacts</span>
              </header>
              <ul className="dup-members">
                {group.contacts.map((c) => (
                  <li key={c.id}>
                    <div>
                      <strong>
                        {c.first_name} {c.last_name}
                      </strong>
                      <p className="muted">
                        {c.email ?? "—"} · {c.phone ?? "—"}
                        {c.title ? ` · ${c.title}` : ""}
                      </p>
                    </div>
                    <div className="dup-actions">
                      {group.contacts
                        .filter((other) => other.id !== c.id)
                        .map((other) => (
                          <button
                            key={other.id}
                            type="button"
                            className="ghost"
                            onClick={() => requestMerge(group, c, other)}
                          >
                            Keep this · merge {other.first_name}
                          </button>
                        ))}
                    </div>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </StateMessage>

      {pending ? (
        <div className="modal-backdrop">
          <div className="modal">
            <h2>Confirm merge</h2>
            <p>
              Keep{" "}
              <strong>
                {pending.primary.first_name} {pending.primary.last_name}
              </strong>{" "}
              and archive{" "}
              <strong>
                {pending.secondary.first_name} {pending.secondary.last_name}
              </strong>
              . Related leads, deals, activities, and tasks move to the primary.
              Nothing is permanently deleted.
            </p>
            <div className="actions">
              <button type="button" onClick={confirmMerge} disabled={busy}>
                {busy ? "Merging…" : "Confirm merge"}
              </button>
              <button
                type="button"
                className="ghost"
                onClick={() => setPending(null)}
                disabled={busy}
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
