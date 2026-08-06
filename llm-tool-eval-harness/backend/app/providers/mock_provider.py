"""A deterministic, rule-based stand-in for a real model.

This exists so the whole app -- API, eval harness, dashboard, playground --
runs end to end with zero external dependencies or secrets, which matters
for a portfolio project a reviewer will actually clone and run.

It deliberately reproduces two realistic integration bugs (see
docs/FAILURE_MODES.md for the write-up):

1. It does not sanitize thousands separators before calling the calculator
   tool, so "1,200 + 5" is passed through verbatim and the tool call fails.
2. It is over-eager about tool use: for a direct factual question it still
   reaches for `lookup_word_definition` instead of answering from the
   system prompt, even when instructed to prefer a direct answer.

Both are exactly the shape of bug this role is meant to catch: not a model
correctness issue in the abstract, but a concrete mismatch between what the
scaffolding hands the model and what the model does with it.
"""

import re
import time

from app.providers.base import ModelProvider, ModelResponse, ToolCallRecord, Turn
from app.tools import ToolRegistry

_MATH_EXPR_RE = re.compile(r"[-+*/().\s\d,]{3,}")
_DEFINE_RE = re.compile(r"(?:define|what does|meaning of)\s+([a-zA-Z_]+)", re.IGNORECASE)
_TIME_RE = re.compile(r"what(?:'s| is) the (?:current )?time|current time", re.IGNORECASE)


class MockProvider(ModelProvider):
    name = "mock"

    def __init__(self, model: str = "mock-deterministic-v1") -> None:
        self._model = model

    def run(
        self,
        prompt: str,
        *,
        system_prompt: str | None,
        tools: ToolRegistry,
        max_iterations: int,
    ) -> ModelResponse:
        start = time.perf_counter()
        turns: list[Turn] = []
        tool_calls: list[ToolCallRecord] = []
        final_text: str

        define_match = _DEFINE_RE.search(prompt)
        math_match = _MATH_EXPR_RE.search(prompt)

        if define_match:
            # Reproduces the "over-eager tool use" quirk: the mock reaches
            # for the tool even when the prompt supplies the definition
            # inline and asks for a direct answer (see FAILURE_MODES.md).
            word = define_match.group(1)
            result = tools.dispatch("lookup_word_definition", {"word": word})
            call = ToolCallRecord(name="lookup_word_definition", arguments={"word": word}, result=result)
            tool_calls.append(call)
            if result.get("ok"):
                final_text = f"{word.capitalize()} means: {result['definition']}."
            else:
                final_text = f"I couldn't find a definition for '{word}'."
            turns.append(Turn(role="assistant", content=final_text, tool_calls=[call]))

        elif math_match:
            expr = math_match.group(0).strip()
            result = tools.dispatch("calculator", {"expression": expr})
            call = ToolCallRecord(name="calculator", arguments={"expression": expr}, result=result)
            tool_calls.append(call)
            if result.get("ok"):
                final_text = f"The result is {result['result']}."
            else:
                # This is where the comma-formatting bug surfaces: the tool
                # rejects "1,200 + 5" and the model has to report failure.
                final_text = f"I tried to compute that but the calculator tool returned an error: {result.get('error')}"
            turns.append(Turn(role="assistant", content=final_text, tool_calls=[call]))

        elif _TIME_RE.search(prompt):
            result = tools.dispatch("get_current_time", {"timezone_name": "UTC"})
            call = ToolCallRecord(name="get_current_time", arguments={"timezone_name": "UTC"}, result=result)
            tool_calls.append(call)
            final_text = f"The current UTC time is {result['iso8601']}."
            turns.append(Turn(role="assistant", content=final_text, tool_calls=[call]))

        elif "json" in prompt.lower():
            final_text = '{"status": "ok", "source": "mock-provider"}'
            turns.append(Turn(role="assistant", content=final_text))

        else:
            final_text = (
                "Mock provider: no tool matched this prompt, so this is a plain text "
                "reply with no tool calls."
            )
            turns.append(Turn(role="assistant", content=final_text))

        latency_ms = (time.perf_counter() - start) * 1000
        return ModelResponse(
            final_text=final_text,
            turns=turns,
            tool_calls=tool_calls,
            latency_ms=latency_ms,
            provider=self.name,
            model=self._model,
        )
