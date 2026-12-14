import { useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { RequireAuth } from "@/components/shared/RequireAuth";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/States";
import { useAuth } from "@/contexts/AuthContext";
import { useNotifications } from "@/hooks/queries";
import { api } from "@/services/api";

export function NotificationsPage() {
  return (
    <RequireAuth>
      <NotificationsContent />
    </RequireAuth>
  );
}

function NotificationsContent() {
  const { user } = useAuth();
  const notifications = useNotifications(!!user);
  const qc = useQueryClient();

  const markRead = async (id: string) => {
    await api(`/api/v1/notifications/${id}/read`, { method: "PATCH" });
    qc.invalidateQueries({ queryKey: ["notifications"] });
  };

  return (
    <AppShell>
      <PageHeader title="Notifications" description="In-app alerts from watchpoint rules. Not emergency-grade delivery." />
      {notifications.isLoading ? <LoadingBlock /> : null}
      {notifications.error ? <ErrorState message={(notifications.error as Error).message} /> : null}
      {!notifications.isLoading && !notifications.data?.length ? <EmptyState title="No notifications" /> : null}
      <div className="space-y-3">
        {(notifications.data || []).map((n) => (
          <div
            key={n.id}
            className={`rounded-xl border border-[var(--line)] p-4 ${n.is_read ? "bg-[var(--surface)]" : "bg-emerald-50 dark:bg-emerald-950/20"}`}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-semibold">{n.title}</p>
                <p className="mt-1 text-sm text-[var(--muted)]">{n.body}</p>
              </div>
              {!n.is_read ? (
                <button type="button" className="text-sm font-medium text-[var(--brand)]" onClick={() => markRead(n.id)}>
                  Mark read
                </button>
              ) : null}
            </div>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
