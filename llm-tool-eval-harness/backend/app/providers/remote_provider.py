import time
from typing import Any

import anthropic

from app.providers.base import ModelProvider, ModelResponse, ToolCallRecord, Turn
from app.tools import ToolRegistry


class RemoteProvider(ModelProvider):
    """Wraps a hosted LLM API (via the `anthropic` SDK's Messages API) and
    drives its tool-use loop: send the prompt with tool schemas attached,
    execute any `tool_use` blocks the model returns against the local
    ToolRegistry, feed the results back as `tool_result` blocks, and repeat
    until the model stops calling tools or `max_iterations` is hit.
    """

    name = "remote"

    def __init__(self, api_key: str, model: str) -> None:
        self._client = anthropic.Anthropic(api_key=api_key)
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
        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
        turns: list[Turn] = []
        all_tool_calls: list[ToolCallRecord] = []
        final_text = ""
        error: str | None = None

        try:
            for _ in range(max_iterations):
                response = self._client.messages.create(
                    model=self._model,
                    max_tokens=1024,
                    system=system_prompt or anthropic.NOT_GIVEN,
                    tools=tools.tool_defs(),
                    messages=messages,
                )

                text_parts = [b.text for b in response.content if b.type == "text"]
                turn_text = "\n".join(text_parts)
                tool_use_blocks = [b for b in response.content if b.type == "tool_use"]

                turn_calls: list[ToolCallRecord] = []
                for block in tool_use_blocks:
                    result = tools.dispatch(block.name, block.input)
                    record = ToolCallRecord(name=block.name, arguments=block.input, result=result)
                    turn_calls.append(record)
                    all_tool_calls.append(record)

                turns.append(Turn(role="assistant", content=turn_text, tool_calls=turn_calls))

                if response.stop_reason != "tool_use":
                    final_text = turn_text
                    break

                messages.append({"role": "assistant", "content": response.content})
                messages.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": str(call.result),
                            }
                            for block, call in zip(tool_use_blocks, turn_calls)
                        ],
                    }
                )
            else:
                final_text = turns[-1].content if turns else ""
                error = f"stopped after hitting max_iterations={max_iterations}"
        except anthropic.APIError as exc:
            error = f"Remote provider API error: {exc}"

        latency_ms = (time.perf_counter() - start) * 1000
        return ModelResponse(
            final_text=final_text,
            turns=turns,
            tool_calls=all_tool_calls,
            latency_ms=latency_ms,
            provider=self.name,
            model=self._model,
            raw_error=error,
        )
