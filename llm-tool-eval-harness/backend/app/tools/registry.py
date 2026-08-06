"""Tool interface layer: JSON-schema declarations plus dispatch.

This is the "tool interfaces" scaffolding referenced in the job description
-- a small, explicit contract between the model and the host application,
independent of any one model provider's function-calling wire format.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.tools import implementations as impl


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[..., dict[str, Any]]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"tool '{spec.name}' already registered")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def list_tools(self) -> list[ToolSpec]:
        return list(self._tools.values())

    def tool_defs(self) -> list[dict[str, Any]]:
        """Render registered tools in the configured provider's tool-use wire format."""
        return [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in self._tools.values()
        ]

    def dispatch(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        spec = self.get(name)
        if spec is None:
            return {"ok": False, "error": f"unknown tool '{name}'"}
        try:
            return spec.handler(**arguments)
        except TypeError as exc:
            return {"ok": False, "error": f"invalid arguments for '{name}': {exc}"}


def _build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="calculator",
            description="Evaluate a basic arithmetic expression and return the numeric result.",
            input_schema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "An arithmetic expression, e.g. '12 * (3 + 4)'",
                    }
                },
                "required": ["expression"],
            },
            handler=impl.calculator,
        )
    )
    registry.register(
        ToolSpec(
            name="get_current_time",
            description="Get the current date and time.",
            input_schema={
                "type": "object",
                "properties": {
                    "timezone_name": {
                        "type": "string",
                        "description": "IANA timezone name, e.g. 'UTC'. Only UTC is supported.",
                    }
                },
                "required": [],
            },
            handler=impl.get_current_time,
        )
    )
    registry.register(
        ToolSpec(
            name="lookup_word_definition",
            description="Look up the definition of a technical term from a fixed glossary.",
            input_schema={
                "type": "object",
                "properties": {"word": {"type": "string", "description": "The term to define"}},
                "required": ["word"],
            },
            handler=impl.lookup_word_definition,
        )
    )
    return registry


default_registry = _build_default_registry()
