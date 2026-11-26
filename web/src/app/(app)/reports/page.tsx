"use client";

import { useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  Pipeline,
  SalesReports,
  getSalesReports,
  listPipelines,
} from "@/lib/api";

export default function ReportsPage() {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [pipelineId, setPipelineId] = useState("");
  const [report, setReport] = useState<SalesReports | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async (id?: string) => {
    setLoading(true);
    setError(null);
    try {
      const p = await listPipelines();
      setPipelines(p.items);
      const selected = id || pipelineId || p.items[0]?.id || "";
      setPipelineId(selected);
      const data = await getSalesReports(selected || undefined);
      setReport(data);
    } finally {
      setLoading(false);
    }
  }, [pipelineId]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load reports");
      setLoading(false);
    });
    // initial load only
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <section className="panel wide">
      <p className="eyebrow">Analytics</p>
      <h1>Sales reports</h1>
      <p className="muted">
        Stage conversion share and pipeline value by owner. Deterministic totals
        from live deals — no paid analytics.
      </p>

      <div className="toolbar">
        <select
          value={pipelineId}
          onChange={(e) => {
            const id = e.target.value;
            setPipelineId(id);
            reload(id).catch((err) =>
              setError(err instanceof Error ? err.message : "Reload failed"),
            );
          }}
        >
          {pipelines.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <button type="button" className="ghost" onClick={() => reload(pipelineId)}>
          Refresh
        </button>
      </div>

      <StateMessage
        loading={loading}
        error={error}
        empty={!loading && !error && !report}
        emptyText="No report data available."
      >
        {report ? (
          <>
            <div className="stat-grid">
              <div className="stat">
                <span className="muted">Open pipeline</span>
                <strong>
                  ${Number(report.open_pipeline_value).toLocaleString()}
                </strong>
              </div>
              <div className="stat">
                <span className="muted">Won</span>
                <strong>${Number(report.won_total).toLocaleString()}</strong>
              </div>
              <div className="stat">
                <span className="muted">Lost</span>
                <strong>${Number(report.lost_total).toLocaleString()}</strong>
              </div>
            </div>

            <h2>Stage conversion</h2>
            {report.stage_conversion.length === 0 ? (
              <p className="muted state-empty">No deals in this pipeline.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Stage</th>
                      <th>Deals</th>
                      <th>Amount</th>
                      <th>Share</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.stage_conversion.map((row) => (
                      <tr key={row.stage_id}>
                        <td>
                          {row.stage_name}
                          {row.is_won ? " (Won)" : row.is_lost ? " (Lost)" : ""}
                        </td>
                        <td>{row.deal_count}</td>
                        <td>${Number(row.total_amount).toLocaleString()}</td>
                        <td>{(row.share_of_pipeline * 100).toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <h2>Pipeline by owner</h2>
            {report.pipeline_by_owner.length === 0 ? (
              <p className="muted state-empty">No owner totals yet.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Owner</th>
                      <th>Open</th>
                      <th>Open $</th>
                      <th>Won</th>
                      <th>Won $</th>
                      <th>Lost</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.pipeline_by_owner.map((row) => (
                      <tr key={row.owner_user_id ?? "unassigned"}>
                        <td>
                          {row.owner_name ?? "Unassigned"}
                          {row.owner_email ? (
                            <span className="muted"> · {row.owner_email}</span>
                          ) : null}
                        </td>
                        <td>{row.open_deal_count}</td>
                        <td>${Number(row.open_amount).toLocaleString()}</td>
                        <td>{row.won_deal_count}</td>
                        <td>${Number(row.won_amount).toLocaleString()}</td>
                        <td>{row.lost_deal_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        ) : null}
      </StateMessage>
    </section>
  );
}
