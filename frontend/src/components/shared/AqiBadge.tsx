import { cn } from "@/utils/cn";

function textColorFor(bg?: string | null) {
  if (!bg) return "text-[var(--ink)]";
  const light = ["#00E400", "#FFFF00", "#50F0E6", "#50CCAA", "#F0E641", "#92D050", "#00B050"].map((c) =>
    c.toLowerCase(),
  );
  return light.includes(bg.toLowerCase()) ? "text-slate-900" : "text-white";
}

export function AqiBadge({
  value,
  category,
  color,
  size = "md",
}: {
  value?: number | null;
  category?: string | null;
  color?: string | null;
  size?: "sm" | "md" | "lg";
}) {
  const bg = color || "#64748B";
  return (
    <div
      className={cn(
        "inline-flex items-center gap-2 rounded-lg px-3 py-1.5",
        size === "lg" && "px-4 py-3",
        textColorFor(bg),
      )}
      style={{ backgroundColor: bg }}
    >
      <span className={cn("telemetry font-semibold", size === "lg" ? "text-3xl" : size === "sm" ? "text-sm" : "text-lg")}>
        {value ?? "—"}
      </span>
      {category ? <span className={cn("font-medium", size === "sm" ? "text-xs" : "text-sm")}>{category}</span> : null}
    </div>
  );
}
