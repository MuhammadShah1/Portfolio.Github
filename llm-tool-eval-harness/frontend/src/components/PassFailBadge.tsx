export default function PassFailBadge({ passed, error }: { passed: boolean; error?: string | null }) {
  if (error) return <span className="badge badge-error">ERROR</span>;
  return <span className={`badge ${passed ? "badge-pass" : "badge-fail"}`}>{passed ? "PASS" : "FAIL"}</span>;
}
