"use client";

import { useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  NextActionItem,
  createTask,
  getNextActions,
} from "@/lib/api";

const KIND_LABEL: Record<string, string> = {
  overdue_task: "Overdue task",
  stale_deal: "Stale deal",
  lead_no_next_step: "Lead needs next step",
};

export default function InboxPage() {
  const [items, setItems] = useState<NextActionItem[]>([]);
  const [explanation, setExplanation] = useState<string>("");
  const [provider, setProvider] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getNextActions();
      const list = (res.result.items as NextActionItem[]) ?? [];
      setItems(list);
      setExplanation(res.explanation);
      setProvider(String(res.result.provider ?? "demo"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load inbox");
      setLoading(false);
    });
  }, [reload]);

  async function onCreateTask(item: NextActionItem) {
    setBusyId(item.id);
    setNotice(null);
    setError(null);
    try {
      const task = await createTask({
        title: `Follow up: ${item.title}`.slice(0, 200),
        description: item.reason,
        priority: item.priority || "medium",
        lead_id: item.lead_id ?? undefined,
        deal_id: item.deal_id ?? undefined,
        contact_id: item.contact_id ?? undefined,
      });
      setNotice(`Task created: ${task.title}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create task");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Next actions</p>
      <h1>Inbox</h1>
      <p className="muted">
        Overdue tasks, stale deals, and leads without a next step — ranked with
        an explainable why. Tasks are created only when you confirm.
      </p>
      {error ? <p className="error" role="alert">{error}</p> : null}
      {notice ? <p className="notice">{notice}</p> : null}

      <div className="toolbar">
        <button type="button" className="ghost" onClick={() => reload()}>
          Refresh
        </button>
        <span className="total-chip">
          <span>Queued</span> {items.length}
        </span>
        <span className="muted">provider {provider || "—"}</span>
      </div>

      {explanation ? <p className="ai-explainer">{explanation}</p> : null}

      <div className="inbox-list">
        <StateMessage
          loading={loading}
          empty={!loading && items.length === 0}
          emptyText="No prioritized actions right now."
        >
          {items.map((item) => (
            <article key={item.id} className="inbox-card">
              <header>
                <span className={`badge kind-${item.kind}`}>
                  {KIND_LABEL[item.kind] ?? item.kind}
                </span>
                <span className="badge priority">{item.priority}</span>
              </header>
              <h2>{item.title}</h2>
              <div className="reason-callout">
                <span className="why-label">Why</span>
                {item.reason}
              </div>
              <div className="actions">
                <button
                  type="button"
                  disabled={busyId === item.id}
                  onClick={() => onCreateTask(item)}
                >
                  {busyId === item.id ? "Creating…" : "Create task"}
                </button>
              </div>
            </article>
          ))}
        </StateMessage>
      </div>
    </section>
  );
}
