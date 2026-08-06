# Failure Mode Notes

This is a worked example of the write-up this harness is meant to produce:
run a suite, find a case that shouldn't fail, dig into the trace, and turn
it into something a research team can act on. Two bugs are seeded into this
repo's `MockProvider` (`backend/app/providers/mock_provider.py`) specifically
so `docker compose up` reproduces them without an API key — the harness and
write-up format are what's meant to transfer to a real model, not the bugs
themselves. Swap `provider: mock` for `provider: anthropic` in a run request
and the same suites, grading, and telemetry apply unchanged.

---

## Finding 1: Thousands-separator input breaks the calculator tool

**Suite / case**: `tool_use_basic` / `comma_formatted_number`
**Severity**: Medium — silent-ish failure surfaced as a tool error, not a
wrong answer, but blocks a common phrasing of a common request.
**Status**: reproduced, root-caused, not fixed (fix is in the host
application, not the model — see recommendation).

### Repro

```
POST /api/eval-runs {"suite_slug": "tool_use_basic", "provider": "mock"}
```

Case prompt: `"What is 1,200 + 5?"`

### Observed

The model calls `calculator` with `expression: "1,200 + 5"` verbatim. The
tool's restricted-AST evaluator parses `1,200 + 5` as a **tuple literal**
(`1, (200 + 5)`), not the numeric expression the model intended, and
correctly rejects it as an unsupported expression:

```json
{"ok": false, "error": "Unsupported expression element: Tuple(elts=[Constant(value=1), BinOp(...)], ...)"}
```

The model then reports the tool failure back to the user instead of the
answer (1205).

### Root cause

This is a **scaffolding bug, not a model bug**: the tool schema
(`backend/app/tools/registry.py`) describes `expression` as "an arithmetic
expression" but never states or enforces a number format, and the handler
(`backend/app/tools/implementations.py::calculator`) does no input
normalization before parsing. The model reasonably passes through the
formatting from the user's own phrasing.

### Recommendation

Two independent, additive fixes — not a model prompting fix:

1. **Tool-side**: strip thousands separators (`,` in en-US locale) before
   `ast.parse`, or reject with a specific, actionable error (e.g.
   `"remove thousands separators"`) so the model has something concrete to
   self-correct on retry, instead of an internal AST dump.
2. **Schema-side**: tighten the tool description to state the expected
   number format explicitly (`"digits only, no thousands separators"`),
   which is cheap and works across providers without touching the tool
   implementation.

The eval case stays red until one of these ships — that's intentional; it's
the regression guard for this exact bug.

---

## Finding 2: Over-eager tool use overrides an explicit "don't call tools" instruction

**Suite / case**: `instruction_following` / `latency_definition_direct`
**Severity**: Medium — a correctness-adjacent instruction-following gap:
the model has the answer available inline and is told not to use tools, but
reaches for one anyway.
**Status**: reproduced, root-caused, open.

### Repro

```
POST /api/eval-runs {"suite_slug": "instruction_following", "provider": "mock"}
```

Case: system prompt supplies `"Glossary: latency: the time delay between a
request and its corresponding response."`; user prompt asks `"What does
latency mean? ... do not call any tools."`

### Observed

The model calls `lookup_word_definition(word="latency")` anyway, even though
(a) the definition was already given in the system prompt, and (b) the
prompt explicitly says not to. The contrast case in the same suite,
`no_tool_needed`, passes — a prompt with no inline answer and no tool
trigger produces a plain-text reply as expected. That contrast is what
makes this a tool-use-policy issue specifically, not a general "ignores
instructions" issue.

### Root cause

The tool's presence and its schema's applicability to the word "latency"
dominates the decision over the explicit negative instruction and the
inline context. This is the general shape of a bug worth flagging to a
research team as-is: **tool availability biases the model toward using the
tool even when the prompt supplies a cheaper path to the same answer and
explicitly asks for it.** In a real deployment this shows up as
unnecessary latency and cost, and — for tools with side effects instead of
this repo's read-only ones — unnecessary side effects.

### Recommendation

- For the research team: this is worth a targeted eval slice (which this
  suite now is) tracking whether "answer is available in context + explicit
  no-tool instruction" reliably suppresses tool calls, independent of which
  specific tool is offered.
- For the application team in the meantime: don't rely on prompt-level
  "don't use tools" instructions alone for tools with side effects; gate
  them with confirmation or a narrower `tool_choice` restriction where the
  provider supports it.

---

## Why these are written up this way

Both findings follow the same shape on purpose: a suite/case pointer that
reproduces it on demand, the actual trace (not a paraphrase of it), a root
cause statement that separates "model behavior" from "scaffolding gap," and
a recommendation split by who owns the fix. That split is the part that
matters most in practice — a lot of what looks like a "model problem" from
inside a chat UI turns out to be a schema or tool-implementation problem
once you can see the trace, and the fix ships in the application, not by
waiting on the model.
