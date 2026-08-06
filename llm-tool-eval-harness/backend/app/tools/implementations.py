"""Deterministic example tools exposed to the model.

Kept intentionally small and dependency-free: the point of this project is
the scaffolding around tool use (schemas, dispatch, tracing, grading), not
the tools themselves. Each tool is pure and side-effect free, which is what
makes case results in the eval harness deterministically gradeable.
"""

import ast
import operator
from datetime import datetime, timezone
from typing import Any

_ALLOWED_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
}
_ALLOWED_UNARY_OPS = {ast.USub: operator.neg, ast.UAdd: operator.pos}


class CalculatorError(ValueError):
    pass


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BIN_OPS:
        return _ALLOWED_BIN_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY_OPS:
        return _ALLOWED_UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise CalculatorError(f"Unsupported expression element: {ast.dump(node)}")


def calculator(expression: str) -> dict[str, Any]:
    """Evaluate a basic arithmetic expression using a restricted AST walker
    (no `eval`/`exec`) so the tool cannot be used for arbitrary code execution."""
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_node(tree.body)
    except (SyntaxError, CalculatorError, ZeroDivisionError, TypeError) as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "result": result}


def get_current_time(timezone_name: str = "UTC") -> dict[str, Any]:
    """Return the current UTC time. Only UTC is supported in this demo;
    non-UTC input is reported back rather than silently ignored."""
    now = datetime.now(timezone.utc)
    return {
        "ok": True,
        "iso8601": now.isoformat(),
        "requested_timezone": timezone_name,
        "note": "demo tool only supports UTC" if timezone_name.upper() != "UTC" else None,
    }


_DEFINITIONS = {
    "idempotent": "describing an operation that produces the same result no matter how many times it's applied",
    "telemetry": "data automatically collected from a remote system for monitoring and analysis",
    "regression": "an unintended change in behavior between two versions of software",
    "latency": "the time delay between a request and its corresponding response",
}


def lookup_word_definition(word: str) -> dict[str, Any]:
    """Look up a definition from a small fixed glossary (stand-in for a
    real dictionary/search API)."""
    definition = _DEFINITIONS.get(word.strip().lower())
    if definition is None:
        return {"ok": False, "error": f"no definition found for '{word}'"}
    return {"ok": True, "word": word, "definition": definition}
