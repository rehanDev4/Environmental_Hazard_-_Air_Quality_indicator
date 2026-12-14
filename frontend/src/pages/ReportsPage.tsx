import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { RequireAuth } from "@/components/shared/RequireAuth";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/States";
import { useReports } from "@/hooks/queries";
import { api } from "@/services/api";

export function ReportsPage() {
  return (
    <RequireAuth>
      <ReportsContent />
    </RequireAuth>
  );
}

function ReportsContent() {
  const reports = useReports(true);
  const qc = useQueryClient();
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    category: "smoke",
    title: "",
    description: "",
    latitude: 31.52,
    longitude: 74.35,
  });

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const body = new FormData();
    Object.entries(form).forEach(([k, v]) => body.append(k, String(v)));
    try {
      await api("/api/v1/reports", { method: "POST", body });
      setForm({ ...form, title: "", description: "" });
      qc.invalidateQueries({ queryKey: ["reports"] });
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to submit report");
    }
  };

  return (
    <AppShell>
      <PageHeader title="Citizen reports" description="Submit visible environmental hazards for moderator review." />
      <form onSubmit={submit} className="mb-6 grid gap-3 rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-4 md:grid-cols-2">
        {error ? <p className="text-sm text-red-600 md:col-span-2">{error}</p> : null}
        <label className="text-sm">
          Category
          <select
            className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
          >
            {["smoke", "odor", "flooding", "fire", "dust", "pollution", "other"].map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          Title
          <input
            required
            className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
          />
        </label>
        <label className="text-sm md:col-span-2">
          Description
          <textarea
            required
            className="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2"
            rows={3}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
        </label>
        <button type="submit" className="rounded-lg bg-[var(--brand)] px-4 py-2 text-sm font-semibold text-white md:col-span-2">
          Submit report
        </button>
      </form>
      {reports.isLoading ? <LoadingBlock /> : null}
      {reports.error ? <ErrorState message={(reports.error as Error).message} /> : null}
      {!reports.isLoading && !reports.data?.length ? <EmptyState title="No reports yet" /> : null}
      <div className="space-y-3">
        {(reports.data || []).map((r) => (
          <div key={r.id} className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
            <p className="text-xs uppercase text-[var(--muted)]">
              {r.category} · {r.status}
            </p>
            <p className="font-semibold">{r.title}</p>
            <p className="text-sm text-[var(--muted)]">{r.description}</p>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
