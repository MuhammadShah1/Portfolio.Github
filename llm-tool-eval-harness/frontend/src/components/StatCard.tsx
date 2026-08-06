interface Props {
  label: string;
  value: string | number;
  tone?: "neutral" | "good" | "bad" | "warn";
}

export default function StatCard({ label, value, tone = "neutral" }: Props) {
  return (
    <div className={`stat-card tone-${tone}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}
