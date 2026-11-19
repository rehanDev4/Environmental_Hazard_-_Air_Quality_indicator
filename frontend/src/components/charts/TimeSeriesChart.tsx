import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function TimeSeriesChart({
  data,
  unit,
}: {
  data: { t: string; value: number }[];
  unit?: string;
}) {
  const mapped = data.map((d) => ({
    ...d,
    label: new Date(d.t).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit" }),
  }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={mapped}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} stroke="var(--muted)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--muted)" unit={unit ? ` ${unit}` : undefined} width={48} />
          <Tooltip
            contentStyle={{
              background: "var(--surface)",
              border: "1px solid var(--line)",
              borderRadius: 12,
            }}
          />
          <Line type="monotone" dataKey="value" stroke="#166534" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
