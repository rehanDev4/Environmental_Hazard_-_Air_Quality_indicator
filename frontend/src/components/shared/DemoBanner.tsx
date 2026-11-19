import { Info } from "lucide-react";

export function DemoBanner({ show }: { show?: boolean }) {
  if (!show) return null;
  return (
    <div className="mb-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-100">
      <Info className="mt-0.5 h-4 w-4 shrink-0" />
      <p>
        Demonstration mode: values are labeled seed data for local development. Configure API keys in{" "}
        <code className="telemetry">.env</code> to enable live providers.
      </p>
    </div>
  );
}
