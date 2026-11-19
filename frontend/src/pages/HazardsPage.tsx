import { useState } from "react";
import { Link } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { LoadingBlock, EmptyState, ErrorState } from "@/components/shared/States";
import { useHazards } from "@/hooks/queries";

export function HazardsPage() {
  const [type, setType] = useState("");
  const hazards = useHazards(type || undefined);

  return (
    <AppShell>
      <PageHeader
        title="Environmental hazards"
        description="Earthquakes, wildfires, floods, storms, and related events from public feeds."
        actions={
          <Link to="/map" className="rounded-lg bg-[var(--brand)] px-3 py-2 text-sm font-semibold text-white">
            Map view
          </Link>
        }
      />
      <select
        className="mb-4 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-sm"
        value={type}
        onChange={(e) => setType(e.target.value)}
      >
        <option value="">All types</option>
        {["earthquake", "wildfire", "flood", "storm", "dust", "thermal", "volcano"].map((t) => (
          <option key={t} value={t}>
            {t}
          </option>
        ))}
      </select>
      {hazards.isLoading ? <LoadingBlock /> : null}
      {hazards.error ? <ErrorState message={(hazards.error as Error).message} /> : null}
      {!hazards.isLoading && !hazards.data?.length ? (
        <EmptyState title="No hazards" description="Seed or ingest hazard feeds to populate this list." />
      ) : null}
      <div className="grid gap-3 md:grid-cols-2">
        {(hazards.data || []).map((h) => (
          <article key={h.id} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4">
            <p className="text-xs uppercase tracking-wide text-[var(--muted)]">
              {h.hazard_type} · {h.severity} · {h.source}
            </p>
            <h3 className="mt-1 font-semibold text-[var(--ink)]">{h.title}</h3>
            <p className="mt-2 text-sm text-[var(--muted)]">{h.description}</p>
            <p className="mt-2 text-xs text-[var(--muted)]">
              {h.event_time ? new Date(h.event_time).toLocaleString() : "Time unknown"}
            </p>
          </article>
        ))}
      </div>
    </AppShell>
  );
}
