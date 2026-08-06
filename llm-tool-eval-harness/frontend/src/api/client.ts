import type {
  ChatResponse,
  EvalCase,
  EvalRun,
  EvalRunDetail,
  EvalSuite,
  TelemetryEvent,
  ToolSchema,
} from "../types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; provider_mode: string }>("/health"),
  listSuites: () => request<EvalSuite[]>("/suites"),
  listSuiteCases: (slug: string) => request<EvalCase[]>(`/suites/${slug}/cases`),
  listEvalRuns: () => request<EvalRun[]>("/eval-runs"),
  getEvalRun: (id: number) => request<EvalRunDetail>(`/eval-runs/${id}`),
  createEvalRun: (suite_slug: string, provider: string) =>
    request<EvalRun>("/eval-runs", { method: "POST", body: JSON.stringify({ suite_slug, provider }) }),
  listTelemetry: (runId?: number) =>
    request<TelemetryEvent[]>(`/telemetry${runId ? `?run_id=${runId}` : ""}`),
  listTools: () => request<ToolSchema[]>("/tools"),
  chat: (message: string, provider: string, system_prompt?: string) =>
    request<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({ message, provider, system_prompt }),
    }),
};
