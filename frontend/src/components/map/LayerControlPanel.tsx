export function LayerControlPanel({
  layers,
  setLayers,
}: {
  layers: { stations: boolean; hazards: boolean; reports: boolean };
  setLayers: (next: { stations: boolean; hazards: boolean; reports: boolean }) => void;
}) {
  const toggle = (key: keyof typeof layers) => setLayers({ ...layers, [key]: !layers[key] });
  return (
    <div className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-3 shadow-sm">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[var(--muted)]">Layers</p>
      {(
        [
          ["stations", "Air quality stations"],
          ["hazards", "Environmental hazards"],
          ["reports", "Citizen reports"],
        ] as const
      ).map(([key, label]) => (
        <label key={key} className="mb-2 flex cursor-pointer items-center gap-2 text-sm last:mb-0">
          <input type="checkbox" checked={layers[key]} onChange={() => toggle(key)} />
          {label}
        </label>
      ))}
    </div>
  );
}
