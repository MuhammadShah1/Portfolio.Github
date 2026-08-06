from app.tools.implementations import calculator, get_current_time, lookup_word_definition
from app.tools.registry import default_registry


def test_calculator_basic_arithmetic():
    result = calculator("12 * (3 + 4)")
    assert result == {"ok": True, "result": 84}


def test_calculator_rejects_non_arithmetic_input():
    # Must not be able to reach __import__ or other builtins via the
    # "expression" field -- this is the whole point of the restricted
    # AST walker instead of eval().
    result = calculator("__import__('os').system('echo hi')")
    assert result["ok"] is False


def test_calculator_division_by_zero_is_handled():
    result = calculator("1 / 0")
    assert result["ok"] is False
    assert "error" in result


def test_get_current_time_defaults_to_utc():
    result = get_current_time()
    assert result["ok"] is True
    assert "iso8601" in result
    assert result["note"] is None


def test_get_current_time_flags_unsupported_timezone():
    result = get_current_time("America/New_York")
    assert result["note"] is not None


def test_lookup_word_definition_known_word():
    result = lookup_word_definition("telemetry")
    assert result["ok"] is True
    assert "definition" in result


def test_lookup_word_definition_unknown_word():
    result = lookup_word_definition("frobnicate")
    assert result["ok"] is False


def test_registry_dispatch_unknown_tool_returns_error_not_exception():
    result = default_registry.dispatch("does_not_exist", {})
    assert result["ok"] is False


def test_registry_anthropic_tool_defs_shape():
    defs = default_registry.anthropic_tool_defs()
    names = {d["name"] for d in defs}
    assert {"calculator", "get_current_time", "lookup_word_definition"} <= names
    for d in defs:
        assert "input_schema" in d and d["input_schema"]["type"] == "object"
