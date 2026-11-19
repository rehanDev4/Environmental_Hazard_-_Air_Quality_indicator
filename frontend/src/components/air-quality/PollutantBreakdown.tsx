export function PollutantBreakdown({
  pollutants,
}: {
  pollutants?: Record<string, { value: number; unit: string }>;
}) {
  const entries = Object.entries(pollutants || {});
  if (!entries.length) {
    return <p className="text-sm text-[var(--muted)]">No pollutant readings available.</p>;
  }
  return (
    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
      {entries.map(([key, val]) => (
        <div key={key} className="rounded-xl border border-[var(--line)] bg-[var(--surface)] px-3 py-3">
          <p className="text-xs uppercase tracking-wide text-[var(--muted)]">{key}</p>
          <p className="telemetry mt-1 text-xl font-semibold text-[var(--ink)]">
            {val.value} <span className="text-xs font-normal text-[var(--muted)]">{val.unit}</span>
          </p>
        </div>
      ))}
    </div>
  );
}
