import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, Cell } from "recharts";
import type { EvalCaseResult } from "../types";

export default function LatencyChart({ results }: { results: EvalCaseResult[] }) {
  const data = results.map((r) => ({
    name: r.case_name,
    latency_ms: Number(r.latency_ms.toFixed(3)),
    passed: r.passed,
  }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
        <XAxis dataKey="name" angle={-30} textAnchor="end" interval={0} height={60} tick={{ fontSize: 11 }} />
        <YAxis unit="ms" tick={{ fontSize: 11 }} />
        <Tooltip
          contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", fontSize: 12 }}
          formatter={(value: number) => [`${value} ms`, "latency"]}
        />
        <Bar dataKey="latency_ms" radius={[4, 4, 0, 0]}>
          {data.map((entry, idx) => (
            <Cell key={idx} fill={entry.passed ? "var(--good)" : "var(--bad)"} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
