"use client";

import { useCallback, useEffect, useState } from "react";
import { StateMessage } from "@/components/StateMessage";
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [pending, setPending] = useState<{
    deal: Deal;
    stageId: string;
    stageName: string;
    isWon: boolean;
    isLost: boolean;
  } | null>(null);
  const [reason, setReason] = useState("");

  const reload = useCallback(async (id?: string) => {
    setLoading(true);
    setError(null);
    try {
      const p = await listPipelines();
      setPipelines(p.items);
      const selected = id || pipelineId || p.items[0]?.id;
      if (!selected) {
        setBoard(null);
        return;
      }
      setPipelineId(selected);
      const b = await getPipelineBoard(selected);
      setBoard(b);
    } finally {
      setLoading(false);
    }
  }, [pipelineId]);

  useEffect(() => {
    reload().catch((err) => {
      setError(err instanceof Error ? err.message : "Failed to load pipeline");
      setLoading(false);
    });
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
    setConfirming(true);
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
    } finally {
      setConfirming(false);
    }
  }

  const hasDeals =
    !!board && board.stages.some((s) => s.deals.length > 0);

  return (
    <section className="panel wide">
      <p className="eyebrow">Kanban</p>
      <h1>Pipeline</h1>
      <p className="muted">
        Move deals between stages. Won and Lost always ask for confirmation so
        totals stay intentional.
      </p>
      {error ? <p className="error" role="alert">{error}</p> : null}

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
            <span className="total-chip">
              <span>Open</span> $
              {Number(board.open_pipeline_value).toLocaleString()}
            </span>
            <span className="total-chip">
              <span>Won</span> ${Number(board.won_total).toLocaleString()}
            </span>
            <span className="total-chip">
              <span>Lost</span> ${Number(board.lost_total).toLocaleString()}
            </span>
          </div>
        ) : null}
      </div>

      <StateMessage
        loading={loading && !board}
        empty={!loading && !board}
        emptyText="No pipeline configured."
      >
        {board ? (
          <>
            {!hasDeals ? (
              <p className="muted state-empty">
                No deals on this board yet — create one under Deals.
              </p>
            ) : null}
            <div className="kanban">
              {board.stages.map((stage) => (
                <div
                  key={stage.stage_id}
                  className={
                    stage.is_won
                      ? "kanban-column stage-won"
                      : stage.is_lost
                        ? "kanban-column stage-lost"
                        : "kanban-column"
                  }
                >
                  <header>
                    <strong>{stage.stage_name}</strong>
                    <span className="muted">
                      {stage.deal_count} · $
                      {Number(stage.total_amount).toLocaleString()}
                    </span>
                  </header>
                  <div className="kanban-cards">
                    {stage.deals.length === 0 ? (
                      <p className="muted state-empty">Empty</p>
                    ) : (
                      stage.deals.map((deal) => (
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
                      ))
                    )}
                  </div>
                </div>
              ))}
            </div>
          </>
        ) : null}
      </StateMessage>

      {pending ? (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal">
            <h2>Confirm {pending.stageName}</h2>
            <p>
              Move <strong>{pending.deal.name}</strong> (
              {pending.deal.currency}{" "}
              {Number(pending.deal.amount).toLocaleString()}) to{" "}
              <strong>{pending.stageName}</strong>? This updates open / won /
              lost totals immediately.
            </p>
            <label>
              {pending.isWon ? "Won reason" : "Lost reason"}
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Optional but recommended"
                autoFocus
              />
            </label>
            <div className="actions">
              <button
                type="button"
                onClick={confirmWonLost}
                disabled={confirming}
              >
                {confirming
                  ? "Saving…"
                  : `Confirm ${pending.isWon ? "Won" : "Lost"}`}
              </button>
              <button
                type="button"
                className="ghost"
                onClick={() => setPending(null)}
                disabled={confirming}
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
