"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Deal,
  Pipeline,
  PipelineBoard,
  getPipelineBoard,
  listPipelines,
  updateDealStage,
} from "@/lib/api";

export default function PipelinePage() {
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [pipelineId, setPipelineId] = useState("");
  const [board, setBoard] = useState<PipelineBoard | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<{
    deal: Deal;
    stageId: string;
    stageName: string;
    isWon: boolean;
    isLost: boolean;
  } | null>(null);
  const [reason, setReason] = useState("");

  const reload = useCallback(async (id?: string) => {
    const p = await listPipelines();
    setPipelines(p.items);
    const selected = id || pipelineId || p.items[0]?.id;
    if (!selected) return;
    setPipelineId(selected);
    const b = await getPipelineBoard(selected);
    setBoard(b);
  }, [pipelineId]);

  useEffect(() => {
    reload().catch((err) =>
      setError(err instanceof Error ? err.message : "Failed to load pipeline"),
    );
    // initial load only
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function moveDeal(deal: Deal, stageId: string) {
    if (deal.stage_id === stageId) return;
    const stage = board?.stages.find((s) => s.stage_id === stageId);
    if (!stage) return;

    if (stage.is_won || stage.is_lost) {
      setPending({
        deal,
        stageId,
        stageName: stage.stage_name,
        isWon: stage.is_won,
        isLost: stage.is_lost,
      });
      setReason("");
      return;
    }

    setError(null);
    try {
      await updateDealStage(deal.id, { stage_id: stageId });
      await reload(pipelineId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Stage update failed");
    }
  }

  async function confirmWonLost() {
    if (!pending) return;
    setError(null);
    try {
      await updateDealStage(pending.deal.id, {
        stage_id: pending.stageId,
        confirm_won_lost: true,
        won_reason: pending.isWon ? reason || undefined : undefined,
        lost_reason: pending.isLost ? reason || undefined : undefined,
      });
      setPending(null);
      setReason("");
      await reload(pipelineId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Confirmation failed");
    }
  }

  return (
    <section className="panel wide">
      <p className="eyebrow">Kanban</p>
      <h1>Pipeline</h1>
      <p className="muted">
        Drag-free stage moves via the stage selector on each deal. Won/Lost
        require confirmation so totals stay intentional.
      </p>
      {error ? <p className="error">{error}</p> : null}

      <div className="toolbar">
        <select
          value={pipelineId}
          onChange={(e) => {
            setPipelineId(e.target.value);
            reload(e.target.value).catch((err) =>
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
        {board ? (
          <div className="totals">
            <span>
              Open:{" "}
              <strong>
                ${Number(board.open_pipeline_value).toLocaleString()}
              </strong>
            </span>
            <span>
              Won: <strong>${Number(board.won_total).toLocaleString()}</strong>
            </span>
            <span>
              Lost: <strong>${Number(board.lost_total).toLocaleString()}</strong>
            </span>
          </div>
        ) : null}
      </div>

      {board ? (
        <div className="kanban">
          {board.stages.map((stage) => (
            <div key={stage.stage_id} className="kanban-column">
              <header>
                <strong>{stage.stage_name}</strong>
                <span className="muted">
                  {stage.deal_count} · $
                  {Number(stage.total_amount).toLocaleString()}
                </span>
              </header>
              <div className="kanban-cards">
                {stage.deals.map((deal) => (
                  <article key={deal.id} className="deal-card">
                    <strong>{deal.name}</strong>
                    <p>
                      {deal.currency} {Number(deal.amount).toLocaleString()}
                    </p>
                    <label>
                      Move to
                      <select
                        value={deal.stage_id}
                        onChange={(e) => moveDeal(deal, e.target.value)}
                      >
                        {board.stages.map((s) => (
                          <option key={s.stage_id} value={s.stage_id}>
                            {s.stage_name}
                          </option>
                        ))}
                      </select>
                    </label>
                  </article>
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="muted">Loading board…</p>
      )}

      {pending ? (
        <div className="modal-backdrop">
          <div className="modal">
            <h2>Confirm {pending.stageName}</h2>
            <p>
              Move <strong>{pending.deal.name}</strong> to{" "}
              <strong>{pending.stageName}</strong>? This updates pipeline totals.
            </p>
            <label>
              {pending.isWon ? "Won reason" : "Lost reason"}
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Optional"
              />
            </label>
            <div className="actions">
              <button type="button" onClick={confirmWonLost}>
                Confirm
              </button>
              <button
                type="button"
                className="ghost"
                onClick={() => setPending(null)}
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
