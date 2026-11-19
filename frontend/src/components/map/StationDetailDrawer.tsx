import { AqiBadge } from "@/components/shared/AqiBadge";
import { PollutantBreakdown } from "@/components/air-quality/PollutantBreakdown";
import { SourceAttribution } from "@/components/shared/SourceAttribution";
import { useAqiStandard } from "@/contexts/AqiStandardContext";

export function StationDetailDrawer({ station, onClose }: { station: any; onClose: () => void }) {
  const { standard } = useAqiStandard();
  const idx = station?.aqi?.indices?.[standard];
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4 shadow-lg">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold text-[var(--ink)]">{station.name}</h3>
          <p className="text-xs text-[var(--muted)]">
            {station.provider || "Unknown provider"} · {station.kind}
            {station.is_demo ? " · demo" : ""}
          </p>
        </div>
        <button type="button" onClick={onClose} className="text-sm text-[var(--muted)]">
          Close
        </button>
      </div>
      <AqiBadge value={idx?.value} category={idx?.category} color={idx?.color} />
      <p className="mt-3 text-sm text-[var(--muted)]">
        Dominant: <span className="text-[var(--ink)]">{station.aqi?.dominant_pollutant || "—"}</span>
      </p>
      <div className="mt-4">
        <PollutantBreakdown pollutants={station.aqi?.pollutants} />
      </div>
      <div className="mt-3">
        <SourceAttribution
          source={station.aqi?.data_quality === "demo" ? "demonstration seed" : station.provider}
          isDemo={station.is_demo}
        />
      </div>
    </div>
  );
}
