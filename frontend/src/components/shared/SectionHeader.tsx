export function SectionHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-3">
      <h2 className="text-sm font-semibold uppercase tracking-[0.08em] text-[var(--muted)]">{title}</h2>
      {subtitle ? <p className="mt-1 text-sm text-[var(--ink)]">{subtitle}</p> : null}
    </div>
  );
}
