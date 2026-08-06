import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { EvalSuite } from "../types";

export default function RunsListPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [provider, setProvider] = useState("auto");
  const [runningSlug, setRunningSlug] = useState<string | null>(null);

  const suites = useQuery({ queryKey: ["suites"], queryFn: api.listSuites });
  const runs = useQuery({ queryKey: ["eval-runs"], queryFn: api.listEvalRuns });

  const createRun = useMutation({
    mutationFn: ({ slug }: { slug: string }) => {
      setRunningSlug(slug);
      return api.createEvalRun(slug, provider);
    },
    onSuccess: (run) => {
      setRunningSlug(null);
      queryClient.invalidateQueries({ queryKey: ["eval-runs"] });
      navigate(`/runs/${run.id}`);
    },
    onError: () => setRunningSlug(null),
  });

  return (
    <div>
      <section className="panel">
        <div className="panel-header">
          <h2>Eval Suites</h2>
          <label className="provider-select">
            Provider
            <select value={provider} onChange={(e) => setProvider(e.target.value)}>
              <option value="auto">auto (Anthropic if configured, else mock)</option>
              <option value="mock">mock</option>
              <option value="anthropic">anthropic</option>
            </select>
          </label>
        </div>

        {suites.isLoading && <p>Loading suites…</p>}
        {suites.isError && <p className="error-text">Failed to load suites: {(suites.error as Error).message}</p>}

        <div className="suite-grid">
          {suites.data?.map((suite: EvalSuite) => (
            <div className="suite-card" key={suite.id}>
              <h3>{suite.name}</h3>
              <p>{suite.description}</p>
              <div className="suite-card-footer">
                <span>{suite.case_count} cases</span>
                <button
                  disabled={createRun.isPending}
                  onClick={() => createRun.mutate({ slug: suite.slug })}
                >
                  {runningSlug === suite.slug && createRun.isPending ? "Running…" : "Run suite"}
                </button>
              </div>
            </div>
          ))}
        </div>
        {createRun.isError && (
          <p className="error-text">Run failed: {(createRun.error as Error).message}</p>
        )}
      </section>

      <section className="panel">
        <h2>Run History</h2>
        {runs.isLoading && <p>Loading runs…</p>}
        {runs.data?.length === 0 && <p className="muted">No runs yet — run a suite above.</p>}
        {runs.data && runs.data.length > 0 && (
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Suite</th>
                <th>Provider / Model</th>
                <th>Status</th>
                <th>Pass</th>
                <th>Fail</th>
                <th>Error</th>
                <th>Avg latency</th>
                <th>Started</th>
              </tr>
            </thead>
            <tbody>
              {runs.data.map((run) => (
                <tr key={run.id} className="clickable-row" onClick={() => navigate(`/runs/${run.id}`)}>
                  <td>{run.id}</td>
                  <td>{run.suite_name}</td>
                  <td>
                    {run.provider} / {run.model}
                  </td>
                  <td>
                    <span className={`badge badge-status-${run.status}`}>{run.status}</span>
                  </td>
                  <td className="num-good">{run.passed_cases}</td>
                  <td className="num-bad">{run.failed_cases}</td>
                  <td className="num-bad">{run.error_cases}</td>
                  <td>{run.avg_latency_ms != null ? `${run.avg_latency_ms.toFixed(2)} ms` : "—"}</td>
                  <td>{new Date(run.started_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
