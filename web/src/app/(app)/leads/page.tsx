"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Lead, createLead, listLeads } from "@/lib/api";

const STATUSES = [
  "new",
  "contacted",
  "qualified",
  "disqualified",
  "converted",
];

export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [title, setTitle] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    const res = await listLeads({
      search: search || undefined,
      status: status || undefined,
      page_size: 50,
    });
    setLeads(res.items);
    setTotal(res.total);
  }, [search, status]);

  useEffect(() => {
    reload().catch((err) =>
      setError(err instanceof Error ? err.message : "Failed to load leads"),
    );
  }, [reload]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createLead({
        title,
        status: "new",
        notes: notes || undefined,
      });
      setTitle("");
      setNotes("");
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Capture</p>
      <h1>Leads</h1>
      <p className="muted">
        Create leads and filter by status or search. Assignment and AI briefs are
        later milestones.
      </p>
      {error ? <p className="error">{error}</p> : null}

      <form className="inline-form" onSubmit={onCreate}>
        <h2>New lead</h2>
        <div className="form-grid">
          <label>
            Title
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </label>
          <label>
            Notes
            <input value={notes} onChange={(e) => setNotes(e.target.value)} />
          </label>
        </div>
        <button type="submit">Create lead</button>
      </form>

      <div className="toolbar">
        <input
          className="search"
          placeholder="Search leads…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <span className="muted">{total} matches</span>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Title</th>
              <th>Status</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            {leads.map((lead) => (
              <tr key={lead.id}>
                <td>{lead.title}</td>
                <td>
                  <span className="badge">{lead.status}</span>
                </td>
                <td>{lead.notes ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
