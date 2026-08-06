"""End-to-end tests of the eval harness against the mock provider.

These pin down the exact pass/fail split, including the two intentionally
seeded "known-issue" cases -- see docs/FAILURE_MODES.md. If a change to the
mock provider or the grading logic flips one of these, that's a signal the
documented bug write-up needs to be revisited too.
"""

from sqlmodel import select

from app.eval.runner import run_suite
from app.models import EvalCaseResult, EvalSuite
from app.providers.mock_provider import MockProvider


def _run(loaded_session, slug: str):
    suite = loaded_session.exec(select(EvalSuite).where(EvalSuite.slug == slug)).first()
    return run_suite(loaded_session, suite, MockProvider(), max_iterations=4)


def test_tool_use_basic_suite_has_one_known_failure(loaded_session):
    run = _run(loaded_session, "tool_use_basic")
    assert run.total_cases == 4
    assert run.passed_cases == 3
    assert run.failed_cases == 1
    assert run.error_cases == 0
    assert run.avg_latency_ms is not None and run.avg_latency_ms >= 0

    results = loaded_session.exec(select(EvalCaseResult).where(EvalCaseResult.run_id == run.id)).all()
    failing = {r.case_name for r in results if not r.passed}
    assert failing == {"comma_formatted_number"}


def test_json_output_format_suite_all_pass(loaded_session):
    run = _run(loaded_session, "json_output_format")
    assert run.passed_cases == run.total_cases == 2
    assert run.failed_cases == 0


def test_instruction_following_suite_surfaces_overeager_tool_use(loaded_session):
    run = _run(loaded_session, "instruction_following")
    assert run.total_cases == 2
    assert run.passed_cases == 1
    assert run.failed_cases == 1

    results = loaded_session.exec(select(EvalCaseResult).where(EvalCaseResult.run_id == run.id)).all()
    by_name = {r.case_name: r for r in results}
    assert by_name["no_tool_needed"].passed is True
    assert by_name["latency_definition_direct"].passed is False
    assert by_name["latency_definition_direct"].tool_calls_made[0]["name"] == "lookup_word_definition"


def test_run_persists_telemetry_events(loaded_session):
    from app.models import TelemetryEvent

    run = _run(loaded_session, "tool_use_basic")
    events = loaded_session.exec(select(TelemetryEvent).where(TelemetryEvent.run_id == run.id)).all()
    event_types = {e.event_type for e in events}
    assert "run_started" in event_types
    assert "run_finished" in event_types
    assert "llm_request" in event_types
    assert "llm_response" in event_types
    assert "tool_call" in event_types
