"use client";

import { useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  Pipeline,
  SalesReports,
  exportSalesReportCsv,
  getSalesReports,
  listPipelines,
  triggerBlobDownload,
} from "@/lib/api";

function BarChart({
  rows,
}: {
  rows: { label: string; value: number; tone?: "won" | "lost" | "neutral" }[];
}) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (
    <div className="bar-chart" role="img" aria-label="Bar chart">
      {rows.map((row) => (
        <div key={row.label} className="bar-row">
          <span className="bar-label">{row.label}</span>
          <div className="bar-track">
            <div
              className={`bar-fill ${row.tone ?? "neutral"}`}
              style={{ width: `${(row.value / max) * 100}%` }}
            />
          </div>
          <span className="bar-value">{row.value}</span>
        </div>
      ))}
    </div>
  );
}

function ShareSvg({
  rows,
}: {
  rows: { label: string; share: number }[];
}) {
  const size = 120;
  const stroke = 14;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  let offset = 0;
  const colors = ["#2bb0a6", "#d4a017", "#7eb8c9", "#c48b6a", "#8f9bb3", "#5d8a7b"];
  return (
    <svg
      className="share-ring"
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      aria-hidden
    >
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="rgba(232,241,244,0.08)"
        strokeWidth={stroke}
      />
      {rows.map((row, i) => {
        const len = Math.max(row.share, 0) * c;
        const el = (
          <circle
            key={row.label}
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={colors[i % colors.length]}
            strokeWidth={stroke}
            strokeDasharray={`${len} ${c - len}`}
            strokeDashoffset={-offset}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        );
        offset += len;
        return el;
      })}
    </svg>
  );
}

export default function ReportsPage() {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [pipelineId, setPipelineId] = useState("");
  const [report, setReport] = useState<SalesReports | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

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

  async function onExport(slice: "stage" | "owner" | "source" | "won_lost") {
    setError(null);
    try {
      const blob = await exportSalesReportCsv(slice, pipelineId || undefined);
      triggerBlobDownload(blob, `sales_report_${slice}.csv`);
      setNotice(`Exported ${slice} CSV.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Analytics</p>
      <h1>Sales reports</h1>
      <p className="muted">
        Stage share, owner totals, lead-source conversion, and won/lost reasons.
        Deterministic calcs — CSS/SVG charts, CSV export, no paid analytics.
      </p>
      {notice ? <p className="notice">{notice}</p> : null}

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
        <button type="button" className="ghost" onClick={() => onExport("stage")}>
          CSV stage
        </button>
        <button type="button" className="ghost" onClick={() => onExport("source")}>
          CSV source
        </button>
        <button type="button" className="ghost" onClick={() => onExport("won_lost")}>
          CSV reasons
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
              <div className="stat">
                <span className="muted">Lead conversion</span>
                <strong>
                  {((report.lead_conversion_rate ?? 0) * 100).toFixed(1)}%
                </strong>
              </div>
            </div>

            <h2>Stage conversion</h2>
            {report.stage_conversion.length === 0 ? (
              <p className="muted state-empty">No deals in this pipeline.</p>
            ) : (
              <div className="report-split">
                <ShareSvg
                  rows={report.stage_conversion.map((r) => ({
                    label: r.stage_name,
                    share: r.share_of_pipeline,
                  }))}
                />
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
              </div>
            )}

            <h2>Lead-source conversion</h2>
            <p className="muted">
              Lead-centric rates (converted ÷ leads). Not deal revenue by source.
            </p>
            {(report.source_conversion ?? []).length === 0 ? (
              <p className="muted state-empty">No leads to chart.</p>
            ) : (
              <>
                <BarChart
                  rows={(report.source_conversion ?? []).map((r) => ({
                    label: r.source_name,
                    value: Math.round(r.conversion_rate * 1000) / 10,
                  }))}
                />
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Source</th>
                        <th>Leads</th>
                        <th>Converted</th>
                        <th>Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(report.source_conversion ?? []).map((row) => (
                        <tr key={row.source_id ?? row.source_name}>
                          <td>{row.source_name}</td>
                          <td>{row.lead_count}</td>
                          <td>{row.converted_count}</td>
                          <td>{(row.conversion_rate * 100).toFixed(1)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}

            <h2>Won / lost reasons</h2>
            {(report.won_lost_reasons ?? []).length === 0 ? (
              <p className="muted state-empty">No closed deals with reasons yet.</p>
            ) : (
              <>
                <BarChart
                  rows={(report.won_lost_reasons ?? []).map((r) => ({
                    label: `${r.outcome}: ${r.display_reason}`,
                    value: r.deal_count,
                    tone: r.outcome === "won" ? "won" : "lost",
                  }))}
                />
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Outcome</th>
                        <th>Reason</th>
                        <th>Deals</th>
                        <th>Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(report.won_lost_reasons ?? []).map((row) => (
                        <tr key={`${row.outcome}-${row.reason_key}`}>
                          <td>{row.outcome}</td>
                          <td>{row.display_reason}</td>
                          <td>{row.deal_count}</td>
                          <td>${Number(row.total_amount).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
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
