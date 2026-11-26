"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { StateMessage } from "@/components/StateMessage";
import {
  Activity,
  Company,
  Contact,
  createActivity,
  createCompany,
  createContact,
  exportContactsCsv,
  importContactsCsv,
  listActivities,
  listCompanies,
  listContacts,
  triggerBlobDownload,
} from "@/lib/api";

export default function ContactsPage() {
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<Activity[]>([]);
  const [timelineLoading, setTimelineLoading] = useState(false);
  const [noteSubject, setNoteSubject] = useState("");
  const [noteBody, setNoteBody] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [companyId, setCompanyId] = useState("");

  const [companyName, setCompanyName] = useState("");
  const [companyDomain, setCompanyDomain] = useState("");

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [c, co] = await Promise.all([
        listContacts({ search: search || undefined, page_size: 50 }),
        listCompanies({ page_size: 50 }),
      ]);
      setContacts(c.items);
      setCompanies(co.items);
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load");
      setLoading(false);
    });
  }, [reload]);

  useEffect(() => {
    if (!selectedId) {
      setTimeline([]);
      return;
    }
    setTimelineLoading(true);
    listActivities({ contact_id: selectedId, chronological: true })
      .then((res) => setTimeline(res.items))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Timeline failed"),
      )
      .finally(() => setTimelineLoading(false));
  }, [selectedId]);

  async function onCreateContact(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await createContact({
        first_name: firstName,
        last_name: lastName,
        email: email || undefined,
        phone: phone || undefined,
        company_id: companyId || undefined,
      });
      setFirstName("");
      setLastName("");
      setEmail("");
      setPhone("");
      setNotice("Contact created. Check Duplicates if email/phone already exists.");
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  async function onCreateCompany(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createCompany({
        name: companyName,
        domain: companyDomain || undefined,
      });
      setCompanyName("");
      setCompanyDomain("");
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create company failed");
    }
  }

  async function onAddNote(e: FormEvent) {
    e.preventDefault();
    if (!selectedId) return;
    setError(null);
    try {
      await createActivity({
        activity_type: "note",
        subject: noteSubject,
        body: noteBody || undefined,
        contact_id: selectedId,
      });
      setNoteSubject("");
      setNoteBody("");
      const res = await listActivities({
        contact_id: selectedId,
        chronological: true,
      });
      setTimeline(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Note failed");
    }
  }

  async function onExport() {
    setError(null);
    try {
      const blob = await exportContactsCsv();
      triggerBlobDownload(blob, "contacts.csv");
      setNotice("Contacts CSV downloaded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    }
  }

  async function onImport(file: File | undefined) {
    if (!file) return;
    setError(null);
    try {
      const result = await importContactsCsv(file);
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

  const companyNameById = Object.fromEntries(companies.map((c) => [c.id, c.name]));

  return (
    <section className="panel wide">
      <p className="eyebrow">Directory</p>
      <h1>Contacts & companies</h1>
      <p className="muted">
        Org-scoped directory with CSV import/export. Select a contact for the
        chronological activity timeline. Review email/phone duplicates before
        merge.
      </p>
      {notice ? <p className="notice">{notice}</p> : null}
      {error ? <p className="error" role="alert">{error}</p> : null}

      <div className="split-forms">
        <form className="inline-form" onSubmit={onCreateContact}>
          <h2>New contact</h2>
          <div className="form-grid">
            <label>
              First name
              <input
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                required
              />
            </label>
            <label>
              Last name
              <input
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                required
              />
            </label>
            <label>
              Email
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label>
              Phone
              <input value={phone} onChange={(e) => setPhone(e.target.value)} />
            </label>
            <label>
              Company
              <select
                value={companyId}
                onChange={(e) => setCompanyId(e.target.value)}
              >
                <option value="">None</option>
                {companies.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <button type="submit">Create contact</button>
        </form>

        <form className="inline-form" onSubmit={onCreateCompany}>
          <h2>New company</h2>
          <div className="form-grid">
            <label>
              Name
              <input
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                required
              />
            </label>
            <label>
              Domain
              <input
                value={companyDomain}
                onChange={(e) => setCompanyDomain(e.target.value)}
              />
            </label>
          </div>
          <button type="submit">Create company</button>
        </form>
      </div>

      <div className="toolbar">
        <input
          className="search"
          placeholder="Search contacts…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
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
        <Link href="/duplicates" className="button-link ghost-link">
          Review duplicates
        </Link>
        <span className="muted">
          {contacts.length} contacts · {companies.length} companies
        </span>
      </div>

      <div className="directory-layout">
        <div className="table-wrap">
          <StateMessage
            loading={loading}
            empty={!loading && contacts.length === 0}
            emptyText="No contacts match this search."
          >
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Company</th>
                </tr>
              </thead>
              <tbody>
                {contacts.map((c) => (
                  <tr
                    key={c.id}
                    className={selectedId === c.id ? "selected" : undefined}
                    onClick={() => setSelectedId(c.id)}
                  >
                    <td>
                      {c.first_name} {c.last_name}
                    </td>
                    <td>{c.email ?? "—"}</td>
                    <td>
                      {c.company_id ? companyNameById[c.company_id] ?? "—" : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </StateMessage>
        </div>

        <aside className="timeline-panel">
          <h2>Activity timeline</h2>
          {!selectedId ? (
            <p className="muted state-empty">Select a contact to view activities.</p>
          ) : (
            <>
              <StateMessage
                loading={timelineLoading}
                empty={!timelineLoading && timeline.length === 0}
                emptyText="No activities yet for this contact."
              >
                <ol className="timeline">
                  {timeline.map((a) => (
                    <li key={a.id}>
                      <span className="timeline-type">{a.activity_type}</span>
                      <strong>{a.subject}</strong>
                      <p className="muted">
                        {new Date(a.occurred_at).toLocaleString()}
                      </p>
                      {a.body ? <p>{a.body}</p> : null}
                    </li>
                  ))}
                </ol>
              </StateMessage>
              <form className="inline-form" onSubmit={onAddNote}>
                <h3>Add note</h3>
                <label>
                  Subject
                  <input
                    value={noteSubject}
                    onChange={(e) => setNoteSubject(e.target.value)}
                    required
                  />
                </label>
                <label>
                  Body
                  <textarea
                    value={noteBody}
                    onChange={(e) => setNoteBody(e.target.value)}
                    rows={3}
                  />
                </label>
                <button type="submit">Save note</button>
              </form>
            </>
          )}
        </aside>
      </div>
    </section>
  );
}
