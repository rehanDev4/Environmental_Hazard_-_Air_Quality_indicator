import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DemoBanner } from "@/components/shared/DemoBanner";
import { LoadingBlock, ErrorState } from "@/components/shared/States";
import {
  ActiveHazardsPreview,
  AqiTrendChart,
  CityComparison,
  CurrentAqiCard,
  DominantPollutants,
  MapQuickLink,
  WeatherStrip,
} from "@/components/dashboard/DashboardPanels";
import { useDashboardSummary } from "@/hooks/queries";

export function DashboardPage() {
  const { data, isLoading, error } = useDashboardSummary();

  return (
    <AppShell>
      <PageHeader
        title="Environmental dashboard"
        description="Live overview for Pakistan focus cities with multi-standard AQI and hazard awareness."
      />
      {isLoading ? <LoadingBlock label="Loading dashboard…" /> : null}
      {error ? <ErrorState message={(error as Error).message} /> : null}
      {data ? (
        <>
          <DemoBanner show={data.is_demo} />
          <div className="mb-6">
            <WeatherStrip weather={data.weather} />
          </div>
          <div className="grid gap-4 xl:grid-cols-3">
            <CurrentAqiCard focus={data.focus_city} />
            <DominantPollutants pollutants={data.focus_city?.pollutants} />
            <MapQuickLink />
          </div>
          <div className="mt-4 grid gap-4 xl:grid-cols-3">
            <div className="xl:col-span-2">
              <AqiTrendChart citySlug={data.focus_city?.city?.slug || "lahore"} />
            </div>
            <ActiveHazardsPreview hazards={data.active_hazards || []} />
          </div>
          <div className="mt-4">
            <CityComparison rankings={data.rankings || []} />
          </div>
        </>
      ) : null}
    </AppShell>
  );
}
