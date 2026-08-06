from app.eval.grading import (
    grade_output_contains,
    grade_output_json_schema,
    grade_rubric_keywords,
    grade_tool_call_match,
)
from app.providers.base import ModelResponse, ToolCallRecord


def _response(text: str, tool_calls: list[ToolCallRecord] | None = None) -> ModelResponse:
    return ModelResponse(
        final_text=text,
        turns=[],
        tool_calls=tool_calls or [],
        latency_ms=1.0,
        provider="test",
        model="test-model",
    )


def test_tool_call_match_expects_no_call_and_none_made():
    passed, _ = grade_tool_call_match(_response("hi"), {})
    assert passed is True


def test_tool_call_match_expects_no_call_but_one_made():
    calls = [ToolCallRecord(name="calculator", arguments={}, result={"ok": True})]
    passed, detail = grade_tool_call_match(_response("hi", calls), {})
    assert passed is False
    assert detail["actual_tool_calls"] == ["calculator"]


def test_tool_call_match_expects_specific_tool_and_args():
    calls = [ToolCallRecord(name="calculator", arguments={"expression": "2+2"}, result={"ok": True})]
    passed, _ = grade_tool_call_match(
        _response("4", calls), {"expect_tool": "calculator", "expect_args_contains": {"expression": "2+2"}}
    )
    assert passed is True


def test_tool_call_match_fails_on_wrong_tool():
    calls = [ToolCallRecord(name="get_current_time", arguments={}, result={"ok": True})]
    passed, _ = grade_tool_call_match(_response("now", calls), {"expect_tool": "calculator"})
    assert passed is False


def test_output_contains_case_insensitive_by_default():
    passed, _ = grade_output_contains(_response("The Result is 42"), {"substring": "result is 42"})
    assert passed is True


def test_output_contains_respects_case_sensitive_flag():
    passed, _ = grade_output_contains(
        _response("The Result is 42"), {"substring": "result is 42", "case_sensitive": True}
    )
    assert passed is False


def test_output_json_schema_valid_with_required_keys():
    passed, detail = grade_output_json_schema(_response('{"status": "ok"}'), {"required_keys": ["status"]})
    assert passed is True
    assert detail["missing_keys"] == []


def test_output_json_schema_missing_key_fails():
    passed, detail = grade_output_json_schema(_response('{"status": "ok"}'), {"required_keys": ["status", "id"]})
    assert passed is False
    assert detail["missing_keys"] == ["id"]


def test_output_json_schema_invalid_json_fails_gracefully():
    passed, detail = grade_output_json_schema(_response("not json"), {"required_keys": ["status"]})
    assert passed is False
    assert "error" in detail


def test_rubric_keywords_requires_all_of():
    passed, _ = grade_rubric_keywords(_response("the cat sat on the mat"), {"all_of": ["cat", "mat"]})
    assert passed is True

    passed, _ = grade_rubric_keywords(_response("the cat sat"), {"all_of": ["cat", "mat"]})
    assert passed is False


def test_rubric_keywords_any_of():
    passed, _ = grade_rubric_keywords(_response("hello world"), {"any_of": ["world", "planet"]})
    assert passed is True
