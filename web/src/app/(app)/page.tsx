"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  getNextActions,
  getPipelineBoard,
  listPipelines,
  listTasks,
} from "@/lib/api";

export default function DashboardPage() {
  const [openValue, setOpenValue] = useState<string>("—");
  const [wonTotal, setWonTotal] = useState<string>("—");
  const [openTasks, setOpenTasks] = useState<string>("—");
  const [nextActions, setNextActions] = useState<string>("—");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [pipelines, tasks, inbox] = await Promise.all([
          listPipelines(),
          listTasks({ status: "open", page_size: 1 }),
          getNextActions({ limit: 50 }),
        ]);
        setOpenTasks(String(tasks.total));
        const items = (inbox.result.items as unknown[]) ?? [];
        setNextActions(String(items.length));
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
        Open pipeline value, tasks, and Next-best-action Inbox count from live
        org data.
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
          <strong>{nextActions}</strong>
        </div>
      </div>
      <div className="actions">
        <Link href="/inbox" className="button-link">
          Open Next-best-action Inbox
        </Link>
        <Link href="/pipeline" className="button-link ghost-link">
          Open pipeline
        </Link>
        <Link href="/leads" className="button-link ghost-link">
          Lead AI assist
        </Link>
      </div>
    </section>
  );
}
