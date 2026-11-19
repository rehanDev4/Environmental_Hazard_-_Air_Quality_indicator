import { useMemo, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { DemoBanner } from "@/components/shared/DemoBanner";
import { LoadingBlock, ErrorState } from "@/components/shared/States";
import { MapCanvas } from "@/components/map/MapCanvas";
import { LayerControlPanel } from "@/components/map/LayerControlPanel";
import { MapLegend } from "@/components/map/MapLegend";
import { StationDetailDrawer } from "@/components/map/StationDetailDrawer";
import { useMapHazards, useMapStations, useReports } from "@/hooks/queries";

export function MapPage() {
  const stations = useMapStations();
  const hazards = useMapHazards();
  const reports = useReports(false);
  const [layers, setLayers] = useState({ stations: true, hazards: true, reports: true });
  const [selected, setSelected] = useState<any>(null);

  const hasDemo = useMemo(() => (stations.data || []).some((s) => s.is_demo), [stations.data]);

  return (
    <AppShell>
      <PageHeader title="GIS map" description="Interactive Leaflet explorer with stations, hazards, and reports." />
      <DemoBanner show={hasDemo} />
      {(stations.isLoading || hazards.isLoading) && <LoadingBlock label="Loading map layers…" />}
      {(stations.error || hazards.error) && (
        <ErrorState message={(stations.error as Error)?.message || (hazards.error as Error)?.message} />
      )}
      <div className="grid gap-4 lg:grid-cols-[1fr_280px]">
        <div className="h-[70vh] overflow-hidden rounded-2xl border border-[var(--line)]">
          <MapCanvas
            stations={stations.data || []}
            hazards={hazards.data || []}
            reports={reports.data || []}
            layers={layers}
            onSelectStation={setSelected}
          />
        </div>
        <div className="space-y-3">
          <LayerControlPanel layers={layers} setLayers={setLayers} />
          <MapLegend />
          {selected ? <StationDetailDrawer station={selected} onClose={() => setSelected(null)} /> : null}
        </div>
      </div>
    </AppShell>
  );
}
