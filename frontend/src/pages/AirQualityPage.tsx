import { useState } from "react";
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
import { useAirQualityHistory, useCities, useCurrentAirQuality } from "@/hooks/queries";

export function AirQualityPage() {
  const cities = useCities();
  const [slug, setSlug] = useState("lahore");
  const aq = useCurrentAirQuality(slug);
  const history = useAirQualityHistory(slug, "pm25");
  const { standard } = useAqiStandard();
  const idx = aq.data?.indices?.[standard];

  return (
    <AppShell>
      <PageHeader
        title="Air quality explorer"
        description="Compare four AQI standards for the same underlying measurements."
        actions={<AqiStandardSwitcher />}
      />
      <div className="mb-4">
        <label className="text-sm text-[var(--muted)]">City</label>
        <select
          className="mt-1 block w-full max-w-sm rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2"
          value={slug}
          onChange={(e) => setSlug(e.target.value)}
        >
          {(cities.data || []).map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>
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
