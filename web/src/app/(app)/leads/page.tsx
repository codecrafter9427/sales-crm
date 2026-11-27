"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  AIResponse,
  Lead,
  SavedView,
  createLead,
  createSavedView,
  deleteSavedView,
  exportLeadsCsv,
  getFollowUpDraft,
  getLeadBrief,
  importLeadsCsv,
  listLeads,
  listSavedViews,
  triggerBlobDownload,
} from "@/lib/api";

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
  const [views, setViews] = useState<SavedView[]>([]);
  const [selectedViewId, setSelectedViewId] = useState("");
  const [viewName, setViewName] = useState("");
  const [title, setTitle] = useState("");
  const [notes, setNotes] = useState("");
  const [selected, setSelected] = useState<Lead | null>(null);
  const [objective, setObjective] = useState("check in");
  const [brief, setBrief] = useState<AIResponse | null>(null);
  const [draft, setDraft] = useState<AIResponse | null>(null);
  const [draftBody, setDraftBody] = useState("");
  const [draftSubject, setDraftSubject] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const reloadViews = useCallback(async () => {
    const res = await listSavedViews("leads");
    setViews(res.items);
  }, []);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listLeads({
        search: search || undefined,
        status: status || undefined,
        page_size: 50,
      });
      setLeads(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [search, status]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load leads");
      setLoading(false);
    });
  }, [reload]);

  useEffect(() => {
    reloadViews().catch(() => {
      /* saved views optional if migration pending */
    });
  }, [reloadViews]);

  function applyView(viewId: string) {
    setSelectedViewId(viewId);
    const view = views.find((v) => v.id === viewId);
    if (!view) return;
    const filters = view.filters ?? {};
    setSearch(typeof filters.search === "string" ? filters.search : "");
    setStatus(typeof filters.status === "string" ? filters.status : "");
  }

  async function saveCurrentView() {
    const name = viewName.trim();
    if (!name) {
      setError("Enter a name for the saved view");
      return;
    }
    setError(null);
    try {
      await createSavedView({
        name,
        entity_type: "leads",
        filters: {
          search: search || undefined,
          status: status || undefined,
        },
      });
      setViewName("");
      setNotice(`Saved view “${name}”.`);
      await reloadViews();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save view failed");
    }
  }

  async function removeSelectedView() {
    if (!selectedViewId) return;
    setError(null);
    try {
      await deleteSavedView(selectedViewId);
      setSelectedViewId("");
      setNotice("Saved view deleted.");
      await reloadViews();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete view failed");
    }
  }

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

  function selectLead(lead: Lead) {
    setSelected(lead);
    setBrief(null);
    setDraft(null);
    setDraftBody("");
    setDraftSubject("");
    setCopied(false);
  }

  async function runBrief() {
    if (!selected) return;
    setBusy("brief");
    setError(null);
    try {
      const res = await getLeadBrief(selected.id);
      setBrief(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lead brief failed");
    } finally {
      setBusy(null);
    }
  }

  async function runDraft() {
    if (!selected) return;
    setBusy("draft");
    setError(null);
    setCopied(false);
    try {
      const res = await getFollowUpDraft(selected.id, objective || "check in");
      setDraft(res);
      setDraftSubject(String(res.result.subject ?? ""));
      setDraftBody(String(res.result.body ?? ""));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Follow-up draft failed");
    } finally {
      setBusy(null);
    }
  }

  async function copyDraft() {
    const text = `${draftSubject}\n\n${draftBody}`.trim();
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      setError("Clipboard copy failed — select and copy manually.");
    }
  }

  async function onExport() {
    setError(null);
    try {
      const blob = await exportLeadsCsv();
      triggerBlobDownload(blob, "leads.csv");
      setNotice("Leads CSV downloaded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    }
  }

  async function onImport(file: File | undefined) {
    if (!file) return;
    setError(null);
    try {
      const result = await importLeadsCsv(file);
      setNotice(
        `Import finished: ${result.created} created, ${result.skipped} skipped.`,
      );
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  const keyPoints = Array.isArray(brief?.result.key_points)
    ? (brief?.result.key_points as string[])
    : [];

  return (
    <section className="panel wide">
      <p className="eyebrow">Capture</p>
      <h1>Leads</h1>
      <p className="muted">
        Create leads, filter by status, CSV import/export, then generate an AI
        lead brief or a draft-only follow-up (never auto-sent).
      </p>
      {notice ? <p className="notice">{notice}</p> : null}
      {error ? <p className="error" role="alert">{error}</p> : null}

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

      <div className="directory-layout">
        <div>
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
            <select
              value={selectedViewId}
              onChange={(e) => applyView(e.target.value)}
              aria-label="Saved views"
            >
              <option value="">Saved views…</option>
              {views.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
            <input
              placeholder="New view name"
              value={viewName}
              onChange={(e) => setViewName(e.target.value)}
            />
            <button type="button" className="ghost" onClick={saveCurrentView}>
              Save view
            </button>
            <button
              type="button"
              className="ghost"
              disabled={!selectedViewId}
              onClick={removeSelectedView}
            >
              Delete view
            </button>
            <button type="button" className="ghost" onClick={onExport}>
              Export CSV
            </button>
            <button
              type="button"
              className="ghost"
              onClick={() => fileRef.current?.click()}
            >
              Import CSV
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".csv,text/csv"
              hidden
              onChange={(e) => onImport(e.target.files?.[0])}
            />
            <span className="muted">{total} matches</span>
          </div>

          <div className="table-wrap">
            <StateMessage
              loading={loading}
              empty={!loading && leads.length === 0}
              emptyText="No leads match this filter."
            >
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
                    <tr
                      key={lead.id}
                      className={selected?.id === lead.id ? "selected" : undefined}
                      onClick={() => selectLead(lead)}
                    >
                      <td>{lead.title}</td>
                      <td>
                        <span className="badge">{lead.status}</span>
                      </td>
                      <td>{lead.notes ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </StateMessage>
          </div>
        </div>

        <div className="timeline-panel">
          <h2>AI assist</h2>
          {selected ? (
            <>
              <p className="muted">
                Selected: <strong>{selected.title}</strong>
              </p>
              <div className="actions">
                <button
                  type="button"
                  disabled={busy === "brief"}
                  onClick={runBrief}
                >
                  {busy === "brief" ? "Summarizing…" : "Lead brief"}
                </button>
              </div>
              {brief ? (
                <div className="ai-block">
                  <p className="ai-label">AI lead brief</p>
                  <p>{String(brief.result.summary ?? "")}</p>
                  {keyPoints.length ? (
                    <ul>
                      {keyPoints.map((point) => (
                        <li key={point}>{point}</li>
                      ))}
                    </ul>
                  ) : null}
                  <p className="muted">{brief.explanation}</p>
                </div>
              ) : null}

              <div className="inline-form">
                <h3>Follow-up draft</h3>
                <label>
                  Objective
                  <input
                    value={objective}
                    onChange={(e) => setObjective(e.target.value)}
                  />
                </label>
                <button
                  type="button"
                  disabled={busy === "draft"}
                  onClick={runDraft}
                >
                  {busy === "draft" ? "Drafting…" : "Draft message"}
                </button>
              </div>
              {draft ? (
                <div className="ai-block">
                  <p className="ai-label">Draft only — never auto-sent</p>
                  <label>
                    Subject
                    <input
                      value={draftSubject}
                      onChange={(e) => setDraftSubject(e.target.value)}
                    />
                  </label>
                  <label>
                    Body
                    <textarea
                      rows={6}
                      value={draftBody}
                      onChange={(e) => setDraftBody(e.target.value)}
                    />
                  </label>
                  <div className="actions">
                    <button type="button" className="ghost" onClick={copyDraft}>
                      {copied ? "Copied" : "Copy draft"}
                    </button>
                  </div>
                  <p className="muted">{draft.explanation}</p>
                </div>
              ) : null}
            </>
          ) : (
            <p className="muted state-empty">
              Select a lead to generate a brief or draft.
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
