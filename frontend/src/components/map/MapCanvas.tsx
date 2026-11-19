import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import { useEffect } from "react";
import type { Hazard } from "@/types";
import { useAqiStandard } from "@/contexts/AqiStandardContext";

function FitPakistan() {
  const map = useMap();
  useEffect(() => {
    map.setView([30.5, 70.5], 5);
  }, [map]);
  return null;
}

export function MapCanvas({
  stations,
  hazards,
  reports,
  layers,
  onSelectStation,
}: {
  stations: any[];
  hazards: Hazard[];
  reports: any[];
  layers: { stations: boolean; hazards: boolean; reports: boolean };
  onSelectStation?: (station: any) => void;
}) {
  const { standard } = useAqiStandard();

  return (
    <MapContainer center={[31.52, 74.35]} zoom={6} className="h-full w-full rounded-2xl" scrollWheelZoom>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitPakistan />
      {layers.stations
        ? stations.map((s) => {
            const idx = s.aqi?.indices?.[standard];
            const color = idx?.color || "#166534";
            return (
              <CircleMarker
                key={s.id}
                center={[s.latitude, s.longitude]}
                radius={s.is_demo ? 8 : 10}
                pathOptions={{
                  color: s.kind === "modeled_grid" ? "#64748B" : color,
                  fillColor: color,
                  fillOpacity: 0.85,
                  weight: 2,
                  dashArray: s.kind === "modeled_grid" ? "4 4" : undefined,
                }}
                eventHandlers={{ click: () => onSelectStation?.(s) }}
              >
                <Popup>
                  <div className="min-w-[160px]">
                    <p className="font-semibold">{s.name}</p>
                    <p className="text-xs">{s.city}</p>
                    <p className="text-xs">
                      AQI: {idx?.value ?? "—"} ({idx?.category || "n/a"})
                    </p>
                    {s.is_demo ? <p className="text-xs text-amber-700">Demonstration station</p> : null}
                  </div>
                </Popup>
              </CircleMarker>
            );
          })
        : null}
      {layers.hazards
        ? hazards
            .filter((h) => h.latitude != null && h.longitude != null)
            .map((h) => (
              <CircleMarker
                key={h.id}
                center={[h.latitude as number, h.longitude as number]}
                radius={9}
                pathOptions={{ color: "#b45309", fillColor: "#f59e0b", fillOpacity: 0.8 }}
              >
                <Popup>
                  <p className="font-semibold">{h.title}</p>
                  <p className="text-xs capitalize">
                    {h.hazard_type} · {h.severity}
                  </p>
                </Popup>
              </CircleMarker>
            ))
        : null}
      {layers.reports
        ? reports.map((r) => (
            <CircleMarker
              key={r.id}
              center={[r.latitude, r.longitude]}
              radius={7}
              pathOptions={{ color: "#1d4ed8", fillColor: "#3b82f6", fillOpacity: 0.8 }}
            >
              <Popup>
                <p className="font-semibold">{r.title}</p>
                <p className="text-xs">{r.category}</p>
              </Popup>
            </CircleMarker>
          ))
        : null}
    </MapContainer>
  );
}
