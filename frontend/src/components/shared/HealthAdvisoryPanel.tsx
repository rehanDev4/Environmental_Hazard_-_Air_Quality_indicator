import type { AqiIndex } from "@/types";

const ADVISORIES: Record<string, string> = {
  Good: "Air quality is satisfactory. Outdoor activities are generally fine for most people.",
  Moderate: "Unusually sensitive people should consider limiting prolonged outdoor exertion.",
  "Unhealthy for Sensitive Groups": "Children, older adults, and people with heart or lung disease should reduce outdoor exertion.",
  Unhealthy: "Everyone may begin to experience health effects; sensitive groups should avoid outdoor exertion.",
  "Very Unhealthy": "Health alert: everyone should avoid prolonged outdoor exertion.",
  Hazardous: "Emergency conditions: avoid outdoor activity; follow local public health guidance.",
  Fair: "Acceptable for most; sensitive individuals may notice mild effects.",
  Poor: "Sensitive groups should reduce outdoor activity.",
  "Very Poor": "General population should limit outdoor exertion.",
  "Extremely Poor": "Avoid outdoor activities; follow official advisories.",
  Satisfactory: "Acceptable air quality with minor concern for sensitive people.",
  "Moderately Polluted": "Sensitive individuals should limit prolonged outdoor exposure.",
  Severe: "Serious health effects possible; avoid outdoor activity.",
};

export function HealthAdvisoryPanel({ index }: { index?: AqiIndex | null }) {
  const category = index?.category || "Unavailable";
  const text = ADVISORIES[category] || "Select a standard with available pollutant coverage to view guidance.";
  return (
    <div className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
      <h3 className="text-sm font-semibold text-[var(--ink)]">Health advisory</h3>
      <p className="mt-2 text-sm text-[var(--muted)]">
        Category: <span className="font-medium text-[var(--ink)]">{category}</span>
      </p>
      <p className="mt-2 text-sm leading-relaxed text-[var(--ink)]">{text}</p>
      <p className="mt-3 text-xs text-[var(--muted)]">
        General public guidance only — not medical advice. Categories differ by AQI standard.
      </p>
    </div>
  );
}
