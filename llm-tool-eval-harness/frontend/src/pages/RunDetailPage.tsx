import { Fragment, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import StatCard from "../components/StatCard";
import PassFailBadge from "../components/PassFailBadge";
import ToolCallTrace from "../components/ToolCallTrace";
import LatencyChart from "../components/LatencyChart";

export default function RunDetailPage() {
  const { id } = useParams();
  const runId = Number(id);
  const [expanded, setExpanded] = useState<number | null>(null);

  const run = useQuery({
    queryKey: ["eval-run", runId],
    queryFn: () => api.getEvalRun(runId),
    enabled: Number.isFinite(runId),
  });

  if (run.isLoading) return <p>Loading run…</p>;
  if (run.isError) return <p className="error-text">Failed to load run: {(run.error as Error).message}</p>;
  if (!run.data) return null;

  const r = run.data;

  return (
    <div>
      <Link to="/" className="back-link">
        ← Back to runs
      </Link>
      <h2>
        Run #{r.id} — {r.suite_name}
      </h2>
      <p className="muted">
        {r.provider} / {r.model} · started {new Date(r.started_at).toLocaleString()}
      </p>

      <div className="stat-row">
        <StatCard label="Total cases" value={r.total_cases} />
        <StatCard label="Passed" value={r.passed_cases} tone="good" />
        <StatCard label="Failed" value={r.failed_cases} tone="bad" />
        <StatCard label="Errored" value={r.error_cases} tone="warn" />
        <StatCard
          label="Avg latency"
          value={r.avg_latency_ms != null ? `${r.avg_latency_ms.toFixed(2)} ms` : "—"}
        />
      </div>

      <section className="panel">
        <h3>Latency by case</h3>
        <LatencyChart results={r.results} />
      </section>

      <section className="panel">
        <h3>Case results</h3>
        <table className="data-table">
          <thead>
            <tr>
              <th></th>
              <th>Case</th>
              <th>Result</th>
              <th>Latency</th>
              <th>Tool calls</th>
            </tr>
          </thead>
          <tbody>
            {r.results.map((res) => (
              <Fragment key={res.id}>
                <tr
                  className="clickable-row"
                  onClick={() => setExpanded(expanded === res.id ? null : res.id)}
                >
                  <td>{expanded === res.id ? "▾" : "▸"}</td>
                  <td>{res.case_name}</td>
                  <td>
                    <PassFailBadge passed={res.passed} error={res.error} />
                  </td>
                  <td>{res.latency_ms.toFixed(3)} ms</td>
                  <td>{res.tool_calls_made.length}</td>
                </tr>
                {expanded === res.id && (
                  <tr className="detail-row">
                    <td colSpan={5}>
                      <div className="case-detail">
                        <div>
                          <span className="io-label">model output</span>
                          <pre>{res.model_output || "(empty)"}</pre>
                        </div>
                        <div>
                          <span className="io-label">grading detail</span>
                          <pre>{JSON.stringify(res.grading_detail, null, 2)}</pre>
                        </div>
                        {res.error && (
                          <div>
                            <span className="io-label">error</span>
                            <pre className="error-text">{res.error}</pre>
                          </div>
                        )}
                        <div>
                          <span className="io-label">tool calls</span>
                          <ToolCallTrace calls={res.tool_calls_made} />
                        </div>
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
