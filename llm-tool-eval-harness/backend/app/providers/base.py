"""Provider-agnostic interface for "run a prompt through a model with tools
available" -- the seam that lets the eval harness and chat playground work
identically against a real hosted LLM API or the local mock, and against
whatever provider gets added next.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.tools import ToolRegistry


@dataclass
class ToolCallRecord:
    name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


@dataclass
class Turn:
    role: str  # "assistant" | "tool"
    content: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)


@dataclass
class ModelResponse:
    final_text: str
    turns: list[Turn]
    tool_calls: list[ToolCallRecord]
    latency_ms: float
    provider: str
    model: str
    raw_error: str | None = None


class ModelProvider(ABC):
    name: str

    @abstractmethod
    def run(
        self,
        prompt: str,
        *,
        system_prompt: str | None,
        tools: ToolRegistry,
        max_iterations: int,
    ) -> ModelResponse:
        """Run `prompt` to completion, executing any tool calls the model
        makes against `tools`, up to `max_iterations` round trips."""
        raise NotImplementedError
