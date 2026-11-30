"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { StateMessage } from "@/components/StateMessage";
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      setLoading(true);
      setError(null);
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
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <section className="panel wide">
      <p className="eyebrow">Dashboard</p>
      <h1>Sales CRM</h1>
      <p className="muted">
        Live pipeline value, open work, and prioritized next actions for this
        org.
      </p>
      <StateMessage loading={loading} error={error}>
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
      </StateMessage>
      <div className="actions">
        <Link href="/inbox" className="button-link">
          Open Inbox
        </Link>
        <Link href="/pipeline" className="button-link ghost-link">
          Pipeline board
        </Link>
        <Link href="/reports" className="button-link ghost-link">
          Reports
        </Link>
        <Link href="/duplicates" className="button-link ghost-link">
          Duplicates
        </Link>
      </div>
    </section>
  );
}
