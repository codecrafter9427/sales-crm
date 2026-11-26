export default function DashboardPage() {
  return (
    <section className="panel">
      <p className="eyebrow">Dashboard</p>
      <h1>Pipeline overview</h1>
      <p className="muted">
        Skeleton metrics only. Live leads-by-stage, pipeline value, and
        Next-best-action Inbox arrive in later milestones.
      </p>
      <div className="stat-grid">
        <div className="stat">
          <span className="muted">Open pipeline</span>
          <strong>—</strong>
        </div>
        <div className="stat">
          <span className="muted">Overdue tasks</span>
          <strong>—</strong>
        </div>
        <div className="stat">
          <span className="muted">Won this month</span>
          <strong>—</strong>
        </div>
        <div className="stat">
          <span className="muted">Next actions</span>
          <strong>Soon</strong>
        </div>
      </div>
      <div className="actions">
        <button type="button" disabled>
          Open Next-best-action Inbox
        </button>
        <button type="button" disabled>
          Create lead
        </button>
      </div>
    </section>
  );
}
