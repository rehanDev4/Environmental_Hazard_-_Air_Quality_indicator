import { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { RequireAuth } from "@/components/shared/RequireAuth";
import { LoadingBlock, EmptyState, ErrorState } from "@/components/shared/States";
import { useAuth } from "@/contexts/AuthContext";
import { useWatchpoints } from "@/hooks/queries";
import { api } from "@/services/api";
import { useQueryClient } from "@tanstack/react-query";

export function WatchpointsPage() {
  return (
    <RequireAuth>
      <WatchpointsContent />
    </RequireAuth>
  );
}

function WatchpointsContent() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const watchpoints = useWatchpoints(!!user);
  const [form, setForm] = useState({
    name: "Home",
    latitude: 31.52,
    longitude: 74.35,
    alert_radius_m: 5000,
    aqi_threshold: 100,
    preferred_aqi_standard: "us_epa_2024",
  });

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    await api("/api/v1/watchpoints", { method: "POST", body: JSON.stringify(form) });
    qc.invalidateQueries({ queryKey: ["watchpoints"] });
  };

  const remove = async (id: string) => {
    await api(`/api/v1/watchpoints/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["watchpoints"] });
  };

  return (
    <AppShell>
      <PageHeader title="Watchpoints" description="Save locations and AQI thresholds for personalized alerts." />
      <form onSubmit={create} className="mb-6 grid gap-3 rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4 md:grid-cols-3">
        {(["name", "latitude", "longitude", "alert_radius_m", "aqi_threshold"] as const).map((key) => (
          <label key={key} className="text-sm">
            <span className="text-[var(--muted)]">{key}</span>
            <input
              className="mt-1 w-full rounded-lg border border-[var(--line)] bg-[var(--bg)] px-3 py-2"
              value={form[key] as any}
              onChange={(e) =>
                setForm({
                  ...form,
                  [key]: key === "name" ? e.target.value : Number(e.target.value),
                })
              }
            />
          </label>
        ))}
        <button type="submit" className="self-end rounded-lg bg-[var(--brand)] px-4 py-2 text-sm font-semibold text-white">
          Add watchpoint
        </button>
      </form>
      {watchpoints.isLoading ? <LoadingBlock /> : null}
      {watchpoints.error ? <ErrorState message={(watchpoints.error as Error).message} /> : null}
      {!watchpoints.isLoading && !watchpoints.data?.length ? <EmptyState title="No watchpoints yet" /> : null}
      <div className="space-y-3">
        {(watchpoints.data || []).map((wp) => (
          <div key={wp.id} className="flex items-center justify-between rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
            <div>
              <p className="font-semibold">{wp.name}</p>
              <p className="text-sm text-[var(--muted)]">
                {wp.latitude.toFixed(3)}, {wp.longitude.toFixed(3)} · threshold {wp.aqi_threshold} · radius {wp.alert_radius_m}m
              </p>
            </div>
            <button type="button" onClick={() => remove(wp.id)} className="text-sm text-red-600">
              Delete
            </button>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
