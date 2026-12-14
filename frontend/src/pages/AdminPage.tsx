import { Navigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { RequireAuth } from "@/components/shared/RequireAuth";
import { StatTile } from "@/components/shared/StatTile";
import { ErrorState, LoadingBlock } from "@/components/shared/States";
import { useAuth } from "@/contexts/AuthContext";
import { useAdminStats, useReports } from "@/hooks/queries";
import { api } from "@/services/api";

export function AdminPage() {
  return (
    <RequireAuth>
      <AdminContent />
    </RequireAuth>
  );
}

function AdminContent() {
  const { user } = useAuth();
  const allowed = user?.role === "admin" || user?.role === "moderator";
  const stats = useAdminStats(!!allowed && user?.role === "admin");
  const reports = useReports(false);
  const qc = useQueryClient();

  if (!allowed) return <Navigate to="/dashboard" replace />;

  const moderate = async (id: string, status: string) => {
    await api(`/api/v1/admin/reports/${id}/moderate`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    qc.invalidateQueries({ queryKey: ["reports"] });
  };

  return (
    <AppShell>
      <PageHeader title="Admin" description="System statistics, provider status, and report moderation." />
      {user!.role === "admin" ? (
        <>
          {stats.isLoading ? <LoadingBlock /> : null}
          {stats.error ? <ErrorState message={(stats.error as Error).message} /> : null}
          {stats.data ? (
            <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <StatTile label="Users" value={stats.data.users} />
              <StatTile label="Cities" value={stats.data.cities} />
              <StatTile label="Active hazards" value={stats.data.hazards_active} />
              <StatTile label="Pending reports" value={stats.data.reports_pending} />
            </div>
          ) : null}
          {stats.data?.providers ? (
            <div className="mb-6 rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4">
              <h3 className="mb-3 font-semibold">Data providers</h3>
              <div className="space-y-2">
                {stats.data.providers.map((p: any) => (
                  <div key={p.code} className="flex justify-between text-sm">
                    <span>{p.name}</span>
                    <span className="telemetry text-[var(--muted)]">{p.last_status}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </>
      ) : null}
      <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4">
        <h3 className="mb-3 font-semibold">Report moderation</h3>
        {(reports.data || []).map((r) => (
          <div key={r.id} className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] pb-3">
            <div>
              <p className="font-medium">{r.title}</p>
              <p className="text-xs text-[var(--muted)]">
                {r.category} · {r.status}
              </p>
            </div>
            <div className="flex gap-2">
              <button type="button" className="rounded-lg bg-emerald-600 px-3 py-1 text-xs text-white" onClick={() => moderate(r.id, "approved")}>
                Approve
              </button>
              <button type="button" className="rounded-lg bg-red-600 px-3 py-1 text-xs text-white" onClick={() => moderate(r.id, "rejected")}>
                Reject
              </button>
            </div>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
