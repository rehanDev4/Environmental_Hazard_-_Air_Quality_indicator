import { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DemoBanner } from "@/components/shared/DemoBanner";
import { AqiBadge } from "@/components/shared/AqiBadge";
import { AqiStandardSwitcher } from "@/components/shared/AqiStandardSwitcher";
import { HealthAdvisoryPanel } from "@/components/shared/HealthAdvisoryPanel";
import { SourceAttribution } from "@/components/shared/SourceAttribution";
import { LoadingBlock, ErrorState } from "@/components/shared/States";
import { PollutantBreakdown } from "@/components/air-quality/PollutantBreakdown";
import { TimeSeriesChart } from "@/components/charts/TimeSeriesChart";
import { useAqiStandard } from "@/contexts/AqiStandardContext";
import { useAirQualityHistory, useCitySearch, useCurrentAirQuality } from "@/hooks/queries";

export function AirQualityPage() {
  const [slug, setSlug] = useState("lahore");
  const [label, setLabel] = useState("Lahore");
  const [query, setQuery] = useState("");
  const [debounced, setDebounced] = useState("");
  const search = useCitySearch(debounced);
  const aq = useCurrentAirQuality(slug);
  const history = useAirQualityHistory(slug, "pm25");
  const { standard } = useAqiStandard();
  const idx = aq.data?.indices?.[standard];

  useEffect(() => {
    const t = window.setTimeout(() => setDebounced(query), 300);
    return () => window.clearTimeout(t);
  }, [query]);

  return (
    <AppShell>
      <PageHeader
        title="Air quality explorer"
        description="Search any catalog city worldwide and compare four AQI standards."
        actions={<AqiStandardSwitcher />}
      />
      <div className="mb-4 max-w-sm">
        <label className="text-sm text-[var(--muted)]">City</label>
        <p className="mt-1 text-sm font-medium text-[var(--ink)]">
          Selected: {label} <span className="text-[var(--muted)]">({slug})</span>
        </p>
        <input
          className="mt-2 w-full rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-sm"
          placeholder="Search cities (e.g. Tokyo, Lagos)…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        {debounced.length >= 2 ? (
          <div className="mt-1 max-h-48 overflow-y-auto rounded-lg border border-[var(--line)] bg-[var(--surface)]">
            {search.isLoading ? <p className="px-3 py-2 text-sm text-[var(--muted)]">Searching…</p> : null}
            {(search.data?.items || []).map((c) => (
              <button
                key={c.slug}
                type="button"
                className="block w-full px-3 py-2 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-900"
                onClick={() => {
                  setSlug(c.slug);
                  setLabel(`${c.name}, ${c.country_code}`);
                  setQuery("");
                  setDebounced("");
                }}
              >
                {c.name}
                <span className="text-[var(--muted)]">
                  {" "}
                  · {c.country_code}
                  {c.is_featured ? " · featured" : ""}
                </span>
              </button>
            ))}
            {!search.isLoading && debounced.length >= 2 && !(search.data?.items || []).length ? (
              <p className="px-3 py-2 text-sm text-[var(--muted)]">No cities match.</p>
            ) : null}
          </div>
        ) : null}
      </div>
      {aq.isLoading ? <LoadingBlock /> : null}
      {aq.error ? <ErrorState message={(aq.error as Error).message} /> : null}
      {aq.data ? (
        <>
          <DemoBanner show={aq.data.is_demo} />
          <div className="grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
            <div className="space-y-4">
              <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
                <AqiBadge value={idx?.value} category={idx?.category} color={idx?.color} size="lg" />
                <p className="mt-3 text-sm">Dominant pollutant: {aq.data.dominant_pollutant || "—"}</p>
                <div className="mt-2">
                  <SourceAttribution source={aq.data.source} measuredAt={aq.data.measured_at} isDemo={aq.data.is_demo} />
                </div>
              </div>
              <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
                <h3 className="mb-3 font-semibold">Pollutant breakdown</h3>
                <PollutantBreakdown pollutants={aq.data.pollutants} />
              </div>
              <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
                <h3 className="mb-3 font-semibold">PM2.5 history</h3>
                {history.data?.points ? <TimeSeriesChart data={history.data.points} unit="µg/m³" /> : null}
              </div>
            </div>
            <HealthAdvisoryPanel index={idx} />
          </div>
        </>
      ) : null}
    </AppShell>
  );
}
