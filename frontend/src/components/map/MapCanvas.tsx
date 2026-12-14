import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import { useEffect } from "react";
import type { Hazard } from "@/types";
import { useAqiStandard } from "@/contexts/AqiStandardContext";

function FitToData({
  stations,
  hazards,
  reports,
  layers,
}: {
  stations: any[];
  hazards: Hazard[];
  reports: any[];
  layers: { stations: boolean; hazards: boolean; reports: boolean };
}) {
  const map = useMap();
  useEffect(() => {
    const points: [number, number][] = [];
    if (layers.stations) {
      for (const s of stations) {
        if (s?.latitude != null && s?.longitude != null) points.push([s.latitude, s.longitude]);
      }
    }
    if (layers.hazards) {
      for (const h of hazards) {
        if (h.latitude != null && h.longitude != null) points.push([h.latitude as number, h.longitude as number]);
      }
    }
    if (layers.reports) {
      for (const r of reports) {
        if (r?.latitude != null && r?.longitude != null) points.push([r.latitude, r.longitude]);
      }
    }
    if (points.length >= 2) {
      map.fitBounds(points, { padding: [40, 40], maxZoom: 6 });
    } else if (points.length === 1) {
      map.setView(points[0], 6);
    } else {
      map.setView([20, 0], 2);
    }
  }, [map, stations, hazards, reports, layers]);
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
    <MapContainer center={[20, 0]} zoom={2} className="h-full w-full rounded-2xl" scrollWheelZoom>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitToData stations={stations} hazards={hazards} reports={reports} layers={layers} />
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
