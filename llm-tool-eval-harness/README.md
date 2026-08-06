# LLM Tool-Use Eval Harness

A full-stack app for exercising a frontier model's tool-use behavior end to
end: a Python/FastAPI backend that wraps a model API with a tool-calling
interface, an evaluation harness that runs a suite of cases against it and
grades the results, structured telemetry for every request and tool call,
and a React/TypeScript dashboard to inspect runs and an interactive
playground to watch tool calls happen live.

It ships two of its own findings as a worked example —
**[docs/FAILURE_MODES.md](docs/FAILURE_MODES.md)** documents two real
integration bugs this harness surfaced while it was being built, written up
the way you'd hand them to a research team.

## Why this project

This is a portfolio piece built to demonstrate the specific slice of work a
senior full-stack GenAI engineer role centers on: integrating pre-release
model APIs into working software — including the tool interfaces,
evaluation harnesses, and telemetry around them — and turning what you
observe into clear, actionable engineering feedback.

| What the role asks for | Where it shows up here |
|---|---|
| Build full-stack apps/services that exercise frontier model capabilities end to end | `backend/` (FastAPI) + `frontend/` (React/TS) — a real, runnable app, not a notebook |
| Integrate model APIs including tool interfaces, eval harnesses, telemetry | `app/providers/` (remote-provider tool-use loop), `app/tools/` (schema + dispatch), `app/eval/` (harness), `app/telemetry/` (structured event log) |
| Diagnose and document model/integration failure modes for a research team | [`docs/FAILURE_MODES.md`](docs/FAILURE_MODES.md) — two bugs, reproduced, root-caused, written up |
| Prototype quickly against shifting requirements | Provider abstraction + mock provider mean new eval suites or tools drop in without touching the rest of the stack |
| Backend service/API design, a modern frontend framework, data modelling, cloud deployment | FastAPI + SQLModel schema (`app/models.py`), React/TS + Vite dashboard, Dockerized with `docker-compose` |
| Second language ecosystem, deep production experience in the first | Python backend (deep: async-ready service design, SQLModel/Pydantic, restricted-AST tool sandboxing) + TypeScript/React frontend (typed API client, React Query, Recharts) |
| Onboard onto unfamiliar codebases quickly | See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the shape of the codebase and the reasoning behind its boundaries |

## Quickstart

### Docker (recommended)

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api/health

No API key required — it runs against a deterministic mock provider by
default (see [Provider modes](#provider-modes) below).

### Local dev, without Docker

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the Vite dev server proxies `/api` to
`localhost:8000`.

### Run the tests

```bash
cd backend
source .venv/bin/activate
pytest -q
```

## Provider modes

Set `provider` per-request to `mock`, `remote`, or `auto` (default:
prefers the remote provider if `LLM_API_KEY` is set, otherwise falls back
to mock). To use a real hosted model API:

```bash
cp .env.example .env   # fill in LLM_API_KEY and LLM_MODEL
docker compose up --build
```

The mock provider exists so the whole stack — dashboard, eval runs,
playground — is fully exercisable with zero external dependencies or
secrets. It's deterministic and rule-based, and it deliberately reproduces
two realistic integration bugs (see [Failure mode notes](docs/FAILURE_MODES.md))
rather than always "working," because a mock that never fails wouldn't
demonstrate what the harness is for.

## What's in each suite

Eval suites live as YAML in `backend/eval_suites/` and load automatically
on backend startup:

- **`tool_use_basic`** — does the model reach for the right tool (and only
  that tool) for unambiguous requests? Includes one seeded known-issue case.
- **`json_output_format`** — can the model be steered to emit
  machine-parseable JSON with required fields, for wiring into downstream
  services rather than a chat UI?
- **`instruction_following`** — does the model respect an explicit "don't
  use tools" instruction when the answer is already available? Includes
  the second seeded known-issue case.

Add a new suite by dropping another YAML file in that directory — see the
existing ones for the schema.

## Project layout

```
backend/
  app/
    providers/   ModelProvider interface + remote + mock implementations
    tools/       JSON-schema tool registry, dispatch, example tools
    eval/        suite loader, runner, grading (pure, provider-agnostic)
    telemetry/   structured event logging
    api/         FastAPI routes
    models.py    SQLModel schema
  eval_suites/   YAML eval suite definitions
  tests/         pytest coverage for tools, grading, and the runner
frontend/
  src/
    pages/       Eval run list, run detail, tool-use playground
    components/  Stat cards, tool-call trace viewer, latency chart
    api/         Typed fetch client
docs/
  ARCHITECTURE.md   design decisions and component boundaries
  FAILURE_MODES.md  two documented bugs this harness surfaced
```

More detail on the design decisions behind these boundaries is in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
