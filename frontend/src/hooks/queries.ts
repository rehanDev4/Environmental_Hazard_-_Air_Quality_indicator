import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";
import type { AirQualityCurrent, City, Hazard, NotificationItem, ReportItem, Watchpoint } from "@/types";

export function useCities(limit = 50) {
  return useQuery({
    queryKey: ["cities", limit],
    queryFn: () => api<{ items: City[]; total: number }>(`/api/v1/cities?limit=${limit}`).then((r) => r.items),
  });
}

export function useCitySearch(q: string, limit = 30) {
  const term = q.trim();
  return useQuery({
    queryKey: ["cities-search", term, limit],
    queryFn: () =>
      api<{ items: City[]; total: number }>(
        `/api/v1/cities?q=${encodeURIComponent(term)}&limit=${limit}`,
      ).then((r) => r),
    enabled: term.length >= 2,
  });
}

export function useDashboardSummary() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<any>("/api/v1/dashboard/summary"),
  });
}

export function useCurrentAirQuality(citySlug: string) {
  return useQuery({
    queryKey: ["aq", citySlug],
    queryFn: () => api<AirQualityCurrent>(`/api/v1/air-quality/current?city=${citySlug}`),
    enabled: !!citySlug,
  });
}

export function useAirQualityHistory(citySlug: string, pollutant = "pm25") {
  return useQuery({
    queryKey: ["aq-history", citySlug, pollutant],
    queryFn: () =>
      api<{ points: { t: string; value: number; unit: string }[] }>(
        `/api/v1/air-quality/history?city=${citySlug}&pollutant=${pollutant}`,
      ),
    enabled: !!citySlug,
  });
}

export function useCity(slug: string) {
  return useQuery({
    queryKey: ["city", slug],
    queryFn: () => api<any>(`/api/v1/cities/${slug}`),
    enabled: !!slug,
  });
}

export function useHazards(hazardType?: string) {
  const q = hazardType ? `?hazard_type=${hazardType}` : "";
  return useQuery({
    queryKey: ["hazards", hazardType || "all"],
    queryFn: () => api<{ items: Hazard[] }>(`/api/v1/hazards${q}`).then((r) => r.items),
  });
}

export function useMapStations() {
  return useQuery({
    queryKey: ["map-stations"],
    queryFn: () => api<{ items: any[] }>("/api/v1/map/stations").then((r) => r.items),
  });
}

export function useMapHazards() {
  return useQuery({
    queryKey: ["map-hazards"],
    queryFn: () => api<{ items: Hazard[] }>("/api/v1/map/hazards").then((r) => r.items),
  });
}

export function useWatchpoints(enabled: boolean) {
  return useQuery({
    queryKey: ["watchpoints"],
    queryFn: () => api<{ items: Watchpoint[] }>("/api/v1/watchpoints").then((r) => r.items),
    enabled,
  });
}

export function useNotifications(enabled: boolean) {
  return useQuery({
    queryKey: ["notifications"],
    queryFn: () => api<{ items: NotificationItem[] }>("/api/v1/notifications").then((r) => r.items),
    enabled,
  });
}

export function useReports(mine = false) {
  return useQuery({
    queryKey: ["reports", mine],
    queryFn: () => api<{ items: ReportItem[] }>(`/api/v1/reports?mine=${mine}`).then((r) => r.items),
  });
}

export function useAdminStats(enabled: boolean) {
  return useQuery({
    queryKey: ["admin-stats"],
    queryFn: () => api<any>("/api/v1/admin/statistics"),
    enabled,
  });
}

export function useSendChat() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { message: string; conversation_id?: string | null; latitude?: number; longitude?: number }) =>
      api<any>("/api/v1/chat/message", { method: "POST", body: JSON.stringify(body) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["conversations"] }),
  });
}
