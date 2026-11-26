"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getPipelineBoard, listPipelines, listTasks } from "@/lib/api";

export default function DashboardPage() {
  const [openValue, setOpenValue] = useState<string>("—");
  const [wonTotal, setWonTotal] = useState<string>("—");
  const [openTasks, setOpenTasks] = useState<string>("—");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [pipelines, tasks] = await Promise.all([
          listPipelines(),
          listTasks({ status: "open", page_size: 1 }),
        ]);
        setOpenTasks(String(tasks.total));
        if (pipelines.items[0]) {
          const board = await getPipelineBoard(pipelines.items[0].id);
          setOpenValue(`$${Number(board.open_pipeline_value).toLocaleString()}`);
          setWonTotal(`$${Number(board.won_total).toLocaleString()}`);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Dashboard load failed");
      }
    })();
  }, []);

  return (
    <section className="panel">
      <p className="eyebrow">Dashboard</p>
      <h1>Pipeline overview</h1>
      <p className="muted">
        Live open pipeline value and open tasks from Milestone 2. Next-best-action
        Inbox arrives in Milestone 3.
      </p>
      {error ? <p className="error">{error}</p> : null}
      <div className="stat-grid">
        <div className="stat">
          <span className="muted">Open pipeline</span>
          <strong>{openValue}</strong>
        </div>
        <div className="stat">
          <span className="muted">Open tasks</span>
          <strong>{openTasks}</strong>
        </div>
        <div className="stat">
          <span className="muted">Won total</span>
          <strong>{wonTotal}</strong>
        </div>
        <div className="stat">
          <span className="muted">Next actions</span>
          <strong>Soon</strong>
        </div>
      </div>
      <div className="actions">
        <Link href="/pipeline" className="button-link">
          Open pipeline
        </Link>
        <Link href="/leads" className="button-link ghost-link">
          Create lead
        </Link>
        <button type="button" disabled>
          Open Next-best-action Inbox
        </button>
      </div>
    </section>
  );
}
