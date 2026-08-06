"""Graders for eval case results.

Each grader is a pure function: (ModelResponse, grading_config) -> (passed, detail).
Keeping them pure and provider-agnostic is what makes them unit-testable
without ever calling a model (see tests/test_grading.py).
"""

import json
from typing import Any

from app.models import GradingType
from app.providers.base import ModelResponse


def _args_subset_match(actual: dict[str, Any], expected_subset: dict[str, Any]) -> bool:
    return all(key in actual and str(actual[key]) == str(val) for key, val in expected_subset.items())


def grade_tool_call_match(response: ModelResponse, config: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    expected_tool = config.get("expect_tool")
    expected_args = config.get("expect_args_contains", {})

    if expected_tool is None:
        passed = len(response.tool_calls) == 0
        return passed, {
            "expected": "no tool call",
            "actual_tool_calls": [c.name for c in response.tool_calls],
        }

    matches = [
        c for c in response.tool_calls
        if c.name == expected_tool and _args_subset_match(c.arguments, expected_args)
    ]
    passed = len(matches) > 0
    return passed, {
        "expected_tool": expected_tool,
        "expected_args_contains": expected_args,
        "actual_tool_calls": [{"name": c.name, "arguments": c.arguments} for c in response.tool_calls],
    }


def grade_output_contains(response: ModelResponse, config: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    substring = config.get("substring", "")
    case_sensitive = config.get("case_sensitive", False)
    haystack = response.final_text if case_sensitive else response.final_text.lower()
    needle = substring if case_sensitive else substring.lower()
    passed = needle in haystack
    return passed, {"expected_substring": substring, "actual_output": response.final_text}


def grade_output_json_schema(response: ModelResponse, config: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    required_keys = config.get("required_keys", [])
    try:
        parsed = json.loads(response.final_text)
    except json.JSONDecodeError as exc:
        return False, {"error": f"output is not valid JSON: {exc}", "actual_output": response.final_text}

    if not isinstance(parsed, dict):
        return False, {"error": "output JSON is not an object", "actual_output": response.final_text}

    missing = [k for k in required_keys if k not in parsed]
    passed = not missing
    return passed, {"required_keys": required_keys, "missing_keys": missing, "parsed": parsed}


def grade_rubric_keywords(response: ModelResponse, config: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    text = response.final_text.lower()
    all_of = [kw.lower() for kw in config.get("all_of", [])]
    any_of = [kw.lower() for kw in config.get("any_of", [])]

    all_ok = all(kw in text for kw in all_of)
    any_ok = any(kw in text for kw in any_of) if any_of else True
    passed = all_ok and any_ok
    return passed, {
        "all_of": all_of,
        "any_of": any_of,
        "missing_required": [kw for kw in all_of if kw not in text],
        "actual_output": response.final_text,
    }


_GRADERS = {
    GradingType.TOOL_CALL_MATCH: grade_tool_call_match,
    GradingType.OUTPUT_CONTAINS: grade_output_contains,
    GradingType.OUTPUT_JSON_SCHEMA: grade_output_json_schema,
    GradingType.RUBRIC_KEYWORDS: grade_rubric_keywords,
}


def grade(grading_type: GradingType, response: ModelResponse, config: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    grader = _GRADERS.get(grading_type)
    if grader is None:
        return False, {"error": f"no grader registered for {grading_type}"}
    return grader(response, config)
