export function MapLegend() {
  return (
    <div className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-3 text-xs text-[var(--muted)] shadow-sm">
      <p className="mb-2 font-semibold uppercase tracking-wide">Legend</p>
      <p>Solid markers: monitoring stations (color = selected AQI)</p>
      <p>Dashed markers: modeled grid estimates</p>
      <p>Amber markers: hazards</p>
      <p>Blue markers: approved citizen reports</p>
      <p className="mt-2">Tiles © OpenStreetMap contributors</p>
    </div>
  );
}
