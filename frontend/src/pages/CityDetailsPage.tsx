import { useParams } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DemoBanner } from "@/components/shared/DemoBanner";
import { AqiBadge } from "@/components/shared/AqiBadge";
import { AqiStandardSwitcher } from "@/components/shared/AqiStandardSwitcher";
import { PollutantBreakdown } from "@/components/air-quality/PollutantBreakdown";
import { LoadingBlock, ErrorState } from "@/components/shared/States";
import { useAqiStandard } from "@/contexts/AqiStandardContext";
import { useCity } from "@/hooks/queries";
import { AqiTrendChart } from "@/components/dashboard/DashboardPanels";

export function CityDetailsPage() {
  const { slug = "lahore" } = useParams();
  const city = useCity(slug);
  const { standard } = useAqiStandard();
  const aq = city.data?.air_quality;
  const idx = aq?.indices?.[standard];

  return (
    <AppShell>
      <PageHeader
        title={city.data?.name || slug}
        description={city.data?.description || "City environmental dashboard"}
        actions={<AqiStandardSwitcher />}
      />
      {city.isLoading ? <LoadingBlock /> : null}
      {city.error ? <ErrorState message={(city.error as Error).message} /> : null}
      {aq ? (
        <>
          <DemoBanner show={aq.is_demo} />
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
              <AqiBadge value={idx?.value} category={idx?.category} color={idx?.color} size="lg" />
              <div className="mt-4">
                <PollutantBreakdown pollutants={aq.pollutants} />
              </div>
            </div>
            <AqiTrendChart citySlug={slug} />
          </div>
        </>
      ) : null}
    </AppShell>
  );
}
