# Architecture

## Goal

This project is scoped around one specific slice of GenAI engineering work:
taking a model API and turning it into software with the scaffolding a
production system actually needs around it — tool interfaces, an evaluation
harness, and telemetry — then using that scaffolding to find and document
real integration bugs.

## Component map

```
┌─────────────────────┐        ┌──────────────────────────────────────┐
│   React / TS SPA     │  HTTP  │              FastAPI backend           │
│  (Vite, react-query)  ├───────►│                                        │
│                       │        │  routes/ ─┬─ eval        (suites, runs)│
│  - Eval run dashboard │        │           ├─ chat         (playground) │
│  - Run detail + trace │        │           ├─ telemetry                │
│  - Tool-use playground│        │           └─ tools                    │
└──────────────────────┘        │                                        │
                                  │  eval/                                 │
                                  │   loader.py  YAML suites → DB          │
                                  │   runner.py  drives a suite end to end │
                                  │   grading.py pure, provider-agnostic   │
                                  │              graders                   │
                                  │                                        │
                                  │  providers/  ModelProvider interface   │
                                  │   anthropic_provider.py (real API,     │
                                  │     drives the tool-use loop)          │
                                  │   mock_provider.py (deterministic,     │
                                  │     zero-dependency demo mode)         │
                                  │                                        │
                                  │  tools/      JSON-schema tool registry │
                                  │              + dispatch                │
                                  │                                        │
                                  │  telemetry/  structured event log      │
                                  └───────────────┬────────────────────────┘
                                                   │ SQLModel / SQLAlchemy
                                                   ▼
                                          SQLite (Postgres-ready)
```

## Why these boundaries

**`ModelProvider` is the seam.** The eval runner, the chat playground, and
(if you added one) a CLI all call `provider.run(prompt, tools=..., ...)` and
get back the same `ModelResponse` shape regardless of whether the provider
is Anthropic's real API or the local mock. That is what lets:

- the whole app run with zero secrets (`MockProvider` is the default when
  `ANTHROPIC_API_KEY` is unset), and
- a real API key be dropped in later without touching the harness, grading,
  routes, or frontend at all.

**Tools are declared once, independent of wire format.** `ToolRegistry`
holds a name, a JSON schema, and a Python handler. `anthropic_tool_defs()`
renders that into Anthropic's specific function-calling format; a second
provider would add its own renderer without changing tool definitions or
handlers. Handlers are pure functions with no side effects, which is what
makes eval cases deterministically gradeable.

**Grading is pure and provider-agnostic.** Each grader is
`(ModelResponse, config) -> (passed, detail)` with no I/O, so the entire
grading layer is unit-tested without ever calling a model
(`tests/test_grading.py`).

**Telemetry is a flat, append-only event log**, not folded into the eval
result rows. That mirrors how you'd actually want it in production: eval
pass/fail is a judgment about correctness, telemetry is a trace of what
happened, and you frequently want to inspect the trace independent of
whether the case passed (e.g. to find a slow tool call in a passing case).

## Request flow: running a suite

1. `POST /api/eval-runs {suite_slug, provider}` resolves a `ModelProvider`
   via `providers/factory.py` (`auto` → Anthropic if configured, else mock).
2. `eval/runner.run_suite` loads the suite's cases, and for each one:
   calls `provider.run(...)`, which internally loops on tool calls against
   the shared `ToolRegistry`; logs `llm_request` / `llm_response` /
   `tool_call` / `tool_result` telemetry events; grades the response with
   the case's configured grader; persists an `EvalCaseResult`.
3. Aggregate pass/fail/error counts and average latency are written back to
   the `EvalRun` row.
4. The frontend polls `GET /api/eval-runs/{id}` and renders the dashboard.

Runs currently execute synchronously in the request handler — acceptable
for a handful of small suites in a demo. A production version would enqueue
the run (e.g. Celery/RQ or a cloud task queue) and stream status via
polling or websockets instead of blocking the HTTP request.

## Data model

- `EvalSuite` 1—N `EvalCase`: the test definitions, loaded from
  `backend/eval_suites/*.yaml` on startup.
- `EvalRun` 1—N `EvalCaseResult`: one row per case per run, with the graded
  outcome, latency, model output, and tool call trace.
- `TelemetryEvent`: append-only, optionally linked to a run and/or case
  result, used for tracing independent of grading.

See `backend/app/models.py` for the SQLModel definitions.

## What would change for a real production deployment

- **Migrations**: swap `SQLModel.metadata.create_all` for Alembic.
- **Async run execution**: background the eval run, add a `RunStatus` push
  channel (SSE/websocket) instead of client polling.
- **Postgres**: `DATABASE_URL` is already externalized; SQLite is a
  deliberate choice for a zero-setup demo, not a hard dependency.
- **AuthN/Z**: none of this is guarded — fine for a local demo, not for a
  shared deployment.
- **Provider fan-out**: `ModelProvider` is designed so a second real
  provider (OpenAI, a self-hosted model) is a new class in `providers/`,
  not a rewrite.
