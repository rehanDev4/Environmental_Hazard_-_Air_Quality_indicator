export function SourceAttribution({ source, measuredAt, isDemo }: { source?: string; measuredAt?: string | null; isDemo?: boolean }) {
  return (
    <p className="text-xs text-[var(--muted)]">
      Source: {source || "unknown"}
      {measuredAt ? ` · Measured ${new Date(measuredAt).toLocaleString()}` : null}
      {isDemo ? " · Labeled demonstration data" : null}
    </p>
  );
}
