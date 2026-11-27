"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
import {
  Deal,
  Pipeline,
  SavedView,
  createDeal,
  createSavedView,
  deleteSavedView,
  listDeals,
  listPipelines,
  listSavedViews,
} from "@/lib/api";

export default function DealsPage() {
  const [deals, setDeals] = useState<Deal[]>([]);
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [name, setName] = useState("");
  const [amount, setAmount] = useState("1000");
  const [pipelineId, setPipelineId] = useState("");
  const [stageId, setStageId] = useState("");
  const [filterPipelineId, setFilterPipelineId] = useState("");
  const [filterStageId, setFilterStageId] = useState("");
  const [search, setSearch] = useState("");
  const [views, setViews] = useState<SavedView[]>([]);
  const [selectedViewId, setSelectedViewId] = useState("");
  const [viewName, setViewName] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const reloadViews = useCallback(async () => {
    const res = await listSavedViews("deals");
    setViews(res.items);
  }, []);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, p] = await Promise.all([
        listDeals({
          page_size: 50,
          search: search || undefined,
          pipeline_id: filterPipelineId || undefined,
          stage_id: filterStageId || undefined,
        }),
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
  }, [pipelineId, search, filterPipelineId, filterStageId]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load deals");
      setLoading(false);
    });
  }, [reload]);

  useEffect(() => {
    reloadViews().catch(() => {
      /* optional until migrated */
    });
  }, [reloadViews]);

  const activePipeline = pipelines.find((p) => p.id === pipelineId);
  const stages = activePipeline
    ? [...activePipeline.stages].sort((a, b) => a.position - b.position)
    : [];
  const filterPipeline = pipelines.find((p) => p.id === filterPipelineId);
  const filterStages = filterPipeline
    ? [...filterPipeline.stages].sort((a, b) => a.position - b.position)
    : [];
  const stageName = Object.fromEntries(
    pipelines.flatMap((p) => p.stages.map((s) => [s.id, s.name])),
  );

  function applyView(viewId: string) {
    setSelectedViewId(viewId);
    const view = views.find((v) => v.id === viewId);
    if (!view) return;
    const filters = view.filters ?? {};
    setSearch(typeof filters.search === "string" ? filters.search : "");
    setFilterPipelineId(
      typeof filters.pipeline_id === "string" ? filters.pipeline_id : "",
    );
    setFilterStageId(
      typeof filters.stage_id === "string" ? filters.stage_id : "",
    );
  }

  async function saveCurrentView() {
    const label = viewName.trim();
    if (!label) {
      setError("Enter a name for the saved view");
      return;
    }
    setError(null);
    try {
      await createSavedView({
        name: label,
        entity_type: "deals",
        filters: {
          search: search || undefined,
          pipeline_id: filterPipelineId || undefined,
          stage_id: filterStageId || undefined,
        },
      });
      setViewName("");
      setNotice(`Saved view “${label}”.`);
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
        Create deals into the default pipeline. Filter/save views here; use
        Pipeline for Kanban stage moves and Won/Lost confirmation.
      </p>
      {notice ? <p className="notice">{notice}</p> : null}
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

      <div className="toolbar">
        <input
          className="search"
          placeholder="Search deals…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          value={filterPipelineId}
          onChange={(e) => {
            setFilterPipelineId(e.target.value);
            setFilterStageId("");
          }}
        >
          <option value="">All pipelines</option>
          {pipelines.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <select
          value={filterStageId}
          onChange={(e) => setFilterStageId(e.target.value)}
          disabled={!filterPipelineId}
        >
          <option value="">All stages</option>
          {filterStages.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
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
      </div>

      <div className="table-wrap">
        <StateMessage
          loading={loading}
          empty={!loading && deals.length === 0}
          emptyText="No deals match this filter."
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
