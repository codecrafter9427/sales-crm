type ComingSoonProps = {
  title: string;
  description?: string;
};

export function ComingSoon({ title, description }: ComingSoonProps) {
  return (
    <section className="coming-soon">
      <p className="eyebrow">Coming Soon</p>
      <h1>{title}</h1>
      <p>
        {description ??
          "This CRM workflow is scaffolded but not implemented yet. Controls below are disabled."}
      </p>
      <div className="actions">
        <button type="button" disabled>
          Create
        </button>
        <button type="button" disabled>
          Import CSV
        </button>
        <button type="button" disabled>
          Export
        </button>
      </div>
    </section>
  );
}
