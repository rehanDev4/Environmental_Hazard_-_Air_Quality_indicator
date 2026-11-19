import { Link } from "react-router-dom";
import { AqiBadge } from "@/components/shared/AqiBadge";
import { SectionHeader } from "@/components/shared/SectionHeader";
import { StatTile } from "@/components/shared/StatTile";
import { SourceAttribution } from "@/components/shared/SourceAttribution";
import { useAqiStandard } from "@/contexts/AqiStandardContext";
import { TimeSeriesChart } from "@/components/charts/TimeSeriesChart";
import { useAirQualityHistory } from "@/hooks/queries";

export function CurrentAqiCard({ focus }: { focus: any }) {
  const { standard } = useAqiStandard();
  const idx = focus?.indices?.[standard];
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
      <SectionHeader title="Current AQI" subtitle={focus?.city?.name || "—"} />
      <AqiBadge value={idx?.value} category={idx?.category} color={idx?.color} size="lg" />
      <p className="mt-3 text-sm text-[var(--muted)]">
        Dominant pollutant: <span className="font-medium text-[var(--ink)]">{focus?.dominant_pollutant || "—"}</span>
      </p>
      <div className="mt-3">
        <SourceAttribution source={focus?.source} measuredAt={focus?.measured_at} isDemo={focus?.is_demo} />
      </div>
    </div>
  );
}

export function WeatherStrip({ weather }: { weather: any }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      <StatTile label="Temp" value={`${weather?.temperature_c ?? "—"}°C`} hint={weather?.is_demo ? "Demo weather" : undefined} />
      <StatTile label="Humidity" value={`${weather?.humidity ?? "—"}%`} />
      <StatTile label="Wind" value={`${weather?.wind_speed ?? "—"} m/s`} />
      <StatTile label="Direction" value={`${weather?.wind_direction ?? "—"}°`} />
      <StatTile label="Pressure" value={`${weather?.pressure ?? "—"} hPa`} />
      <StatTile label="Conditions" value={weather?.conditions || "—"} />
    </div>
  );
}

export function DominantPollutants({ pollutants }: { pollutants?: Record<string, any> }) {
  const top = Object.entries(pollutants || {}).slice(0, 4);
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
      <SectionHeader title="Pollutants" subtitle="Latest concentrations" />
      <div className="space-y-3">
        {top.map(([k, v]) => (
          <div key={k} className="flex items-center justify-between border-b border-[var(--line)] pb-2 last:border-0">
            <span className="text-sm uppercase text-[var(--muted)]">{k}</span>
            <span className="telemetry text-sm font-semibold">
              {v.value} {v.unit}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ActiveHazardsPreview({ hazards }: { hazards: any[] }) {
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
      <SectionHeader title="Active hazards" subtitle="Recent environmental events" />
      <div className="space-y-3">
        {(hazards || []).slice(0, 5).map((h) => (
          <div key={h.id} className="rounded-lg border border-[var(--line)] px-3 py-2">
            <p className="text-sm font-medium text-[var(--ink)]">{h.title}</p>
            <p className="text-xs capitalize text-[var(--muted)]">
              {h.hazard_type} · {h.severity}
            </p>
          </div>
        ))}
        {!hazards?.length ? <p className="text-sm text-[var(--muted)]">No active hazards in database.</p> : null}
      </div>
      <Link to="/hazards" className="mt-4 inline-block text-sm font-semibold text-[var(--brand)]">
        View all hazards →
      </Link>
    </div>
  );
}

export function CityComparison({ rankings }: { rankings: any[] }) {
  const { standard } = useAqiStandard();
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
      <SectionHeader title="City comparison" subtitle={`Ranked by ${standard}`} />
      <div className="space-y-2">
        {(rankings || []).map((r) => (
          <Link
            key={r.slug}
            to={`/cities/${r.slug}`}
            className="flex items-center justify-between rounded-lg px-2 py-2 hover:bg-slate-50 dark:hover:bg-slate-900"
          >
            <span className="text-sm font-medium">{r.city}</span>
            <AqiBadge value={r.aqi} category={r.category} color={r.color} size="sm" />
          </Link>
        ))}
      </div>
    </div>
  );
}

export function AqiTrendChart({ citySlug }: { citySlug: string }) {
  const history = useAirQualityHistory(citySlug, "pm25");
  return (
    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-5">
      <SectionHeader title="PM2.5 trend" subtitle={`${citySlug} · last readings`} />
      {history.isLoading ? <p className="text-sm text-[var(--muted)]">Loading chart…</p> : null}
      {history.data?.points?.length ? (
        <TimeSeriesChart data={history.data.points} unit="µg/m³" />
      ) : (
        <p className="text-sm text-[var(--muted)]">No history points yet.</p>
      )}
    </div>
  );
}

export function MapQuickLink() {
  return (
    <Link
      to="/map"
      className="block overflow-hidden rounded-2xl border border-[var(--line)] bg-gradient-to-br from-[#14532D] to-[#166534] p-5 text-white"
    >
      <p className="text-sm uppercase tracking-wide text-emerald-100">GIS explorer</p>
      <p className="mt-2 text-xl font-bold">Open interactive environmental map</p>
      <p className="mt-2 text-sm text-emerald-100">Stations, hazards, reports, and watchpoints on Leaflet + OSM.</p>
    </Link>
  );
}
