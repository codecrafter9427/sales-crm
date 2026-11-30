"use client";

import { useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import { AuditEvent, listAuditEvents } from "@/lib/api";

export default function AuditPage() {
  const [items, setItems] = useState<AuditEvent[]>([]);
  const [total, setTotal] = useState(0);
  const [entityType, setEntityType] = useState("deal");
  const [entityId, setEntityId] = useState("");
  const [action, setAction] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listAuditEvents({
        entity_type: entityType || undefined,
        entity_id: entityId.trim() || undefined,
        action: action || undefined,
        page_size: 50,
      });
      setItems(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [entityType, entityId, action]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load audit history");
      setLoading(false);
    });
  }, [reload]);

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">History</p>
          <h1>Audit trail</h1>
          <p className="muted">
            Org-scoped lead and deal changes (stage, field updates, archive).
            Not a security certification — operational visibility for pilots.
          </p>
        </div>
      </header>

      <section className="panel">
        <div className="toolbar">
          <label>
            Entity
            <select
              value={entityType}
              onChange={(e) => setEntityType(e.target.value)}
            >
              <option value="">All</option>
              <option value="deal">Deal</option>
              <option value="lead">Lead</option>
              <option value="contact">Contact</option>
              <option value="saved_view">Saved view</option>
              <option value="connector_api_key">Connector key</option>
            </select>
          </label>
          <label>
            Entity ID
            <input
              value={entityId}
              onChange={(e) => setEntityId(e.target.value)}
              placeholder="Optional UUID"
            />
          </label>
          <label>
            Action
            <select value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="">All</option>
              <option value="stage_change">stage_change</option>
              <option value="update">update</option>
              <option value="archive">archive</option>
              <option value="merge">merge</option>
            </select>
          </label>
          <button type="button" className="ghost" onClick={() => reload()}>
            Refresh
          </button>
        </div>

        <StateMessage
          loading={loading}
          error={error}
          empty={!loading && !error && items.length === 0}
          emptyText="No audit events match these filters."
        />

        {!loading && items.length > 0 ? (
          <>
            <p className="muted">{total} event(s)</p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Entity</th>
                    <th>Action</th>
                    <th>Summary</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((ev) => (
                    <tr key={ev.id}>
                      <td>{new Date(ev.created_at).toLocaleString()}</td>
                      <td>
                        <code>
                          {ev.entity_type}
                          {ev.entity_id ? ` · ${ev.entity_id.slice(0, 8)}` : ""}
                        </code>
                      </td>
                      <td>{ev.action}</td>
                      <td>{ev.summary}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : null}
      </section>
    </div>
  );
}
