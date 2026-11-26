"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  Deal,
  Pipeline,
  createDeal,
  listDeals,
  listPipelines,
} from "@/lib/api";

export default function DealsPage() {
  const [deals, setDeals] = useState<Deal[]>([]);
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [name, setName] = useState("");
  const [amount, setAmount] = useState("1000");
  const [pipelineId, setPipelineId] = useState("");
  const [stageId, setStageId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, p] = await Promise.all([
        listDeals({ page_size: 50 }),
        listPipelines(),
      ]);
      setDeals(d.items);
      setPipelines(p.items);
      if (!pipelineId && p.items[0]) {
        setPipelineId(p.items[0].id);
        const firstOpen = [...p.items[0].stages]
          .sort((a, b) => a.position - b.position)
          .find((s) => !s.is_won && !s.is_lost);
        if (firstOpen) setStageId(firstOpen.id);
      }
    } finally {
      setLoading(false);
    }
  }, [pipelineId]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load deals");
      setLoading(false);
    });
  }, [reload]);

  const activePipeline = pipelines.find((p) => p.id === pipelineId);
  const stages = activePipeline
    ? [...activePipeline.stages].sort((a, b) => a.position - b.position)
    : [];
  const stageName = Object.fromEntries(
    pipelines.flatMap((p) => p.stages.map((s) => [s.id, s.name])),
  );

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createDeal({
        name,
        pipeline_id: pipelineId,
        stage_id: stageId,
        amount,
        currency: "USD",
      });
      setName("");
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Revenue</p>
      <h1>Deals</h1>
      <p className="muted">
        Create deals into the default pipeline. Use Pipeline for Kanban stage
        moves and Won/Lost confirmation.
      </p>
      {error ? <p className="error" role="alert">{error}</p> : null}

      <form className="inline-form" onSubmit={onCreate}>
        <h2>New deal</h2>
        <div className="form-grid">
          <label>
            Name
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </label>
          <label>
            Amount (USD)
            <input
              type="number"
              min="0"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
            />
          </label>
          <label>
            Pipeline
            <select
              value={pipelineId}
              onChange={(e) => {
                setPipelineId(e.target.value);
                const p = pipelines.find((x) => x.id === e.target.value);
                const open = p
                  ? [...p.stages]
                      .sort((a, b) => a.position - b.position)
                      .find((s) => !s.is_won && !s.is_lost)
                  : null;
                setStageId(open?.id ?? "");
              }}
              required
            >
              {pipelines.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Stage
            <select
              value={stageId}
              onChange={(e) => setStageId(e.target.value)}
              required
            >
              {stages.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        <button type="submit">Create deal</button>
      </form>

      <div className="table-wrap">
        <StateMessage
          loading={loading}
          empty={!loading && deals.length === 0}
          emptyText="No deals yet — create one above."
        >
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Amount</th>
                <th>Stage</th>
                <th>Probability</th>
              </tr>
            </thead>
            <tbody>
              {deals.map((deal) => (
                <tr key={deal.id}>
                  <td>{deal.name}</td>
                  <td>
                    {deal.currency} {Number(deal.amount).toLocaleString()}
                  </td>
                  <td>{stageName[deal.stage_id] ?? deal.stage_id.slice(0, 8)}</td>
                  <td>{deal.probability}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </StateMessage>
      </div>
    </section>
  );
}
