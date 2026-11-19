import { useAqiStandard } from "@/contexts/AqiStandardContext";
import type { AqiStandardId } from "@/types";
import { cn } from "@/utils/cn";

const OPTIONS: { id: AqiStandardId; label: string }[] = [
  { id: "us_epa_2024", label: "US EPA 2024" },
  { id: "eea", label: "EEA" },
  { id: "punjab_peqs", label: "Punjab PEQS" },
  { id: "india_cpcb", label: "India CPCB" },
];

export function AqiStandardSwitcher() {
  const { standard, setStandard } = useAqiStandard();
  return (
    <div className="inline-flex flex-wrap gap-1 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-1">
      {OPTIONS.map((opt) => (
        <button
          key={opt.id}
          type="button"
          onClick={() => setStandard(opt.id)}
          className={cn(
            "focus-ring rounded-lg px-3 py-1.5 text-xs font-semibold transition",
            standard === opt.id
              ? "bg-[var(--brand)] text-white"
              : "text-[var(--muted)] hover:bg-slate-100 dark:hover:bg-slate-800",
          )}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
