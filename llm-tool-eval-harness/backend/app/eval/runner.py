"""Executes an EvalSuite against a provider and persists results + telemetry.

This is the core "evaluation harness" from the job description: it exercises
the model against a fixed suite of cases, grades each deterministically, and
records enough telemetry (per-request latency, tool call traces, errors) to
diagnose *why* a case failed, not just that it did.
"""

from datetime import datetime, timezone

from sqlmodel import Session, select

from app.eval.grading import grade
from app.models import (
    EvalCase,
    EvalCaseResult,
    EvalRun,
    EvalSuite,
    RunStatus,
    TelemetryEvent,
    TelemetryEventType,
)
from app.providers.base import ModelProvider
from app.tools import default_registry


def _log(session: Session, run_id: int, event_type: TelemetryEventType, payload: dict, latency_ms: float | None = None, case_result_id: int | None = None) -> None:
    session.add(
        TelemetryEvent(
            run_id=run_id,
            case_result_id=case_result_id,
            event_type=event_type,
            payload=payload,
            latency_ms=latency_ms,
        )
    )


def run_suite(session: Session, suite: EvalSuite, provider: ModelProvider, max_iterations: int) -> EvalRun:
    cases = session.exec(select(EvalCase).where(EvalCase.suite_id == suite.id)).all()

    run = EvalRun(
        suite_id=suite.id,
        provider=provider.name,
        model=getattr(provider, "_model", provider.name),
        status=RunStatus.RUNNING,
        total_cases=len(cases),
    )
    session.add(run)
    session.commit()
    session.refresh(run)

    _log(session, run.id, TelemetryEventType.RUN_STARTED, {"suite": suite.slug, "case_count": len(cases)})
    session.commit()

    latencies: list[float] = []
    passed = failed = errored = 0

    for case in cases:
        _log(session, run.id, TelemetryEventType.LLM_REQUEST, {"case": case.name, "prompt": case.prompt})
        session.commit()

        response = provider.run(
            case.prompt,
            system_prompt=case.system_prompt,
            tools=default_registry,
            max_iterations=max_iterations,
        )
        latencies.append(response.latency_ms)

        _log(
            session,
            run.id,
            TelemetryEventType.LLM_RESPONSE,
            {"case": case.name, "final_text": response.final_text, "error": response.raw_error},
            latency_ms=response.latency_ms,
        )
        for call in response.tool_calls:
            _log(
                session,
                run.id,
                TelemetryEventType.TOOL_CALL,
                {"case": case.name, "tool": call.name, "arguments": call.arguments},
            )
            _log(
                session,
                run.id,
                TelemetryEventType.TOOL_RESULT,
                {"case": case.name, "tool": call.name, "result": call.result},
            )

        if response.raw_error:
            case_passed = False
            detail: dict = {"error": response.raw_error}
            errored += 1
            _log(session, run.id, TelemetryEventType.ERROR, {"case": case.name, "error": response.raw_error})
        else:
            case_passed, detail = grade(case.grading_type, response, case.grading_config)
            if case_passed:
                passed += 1
            else:
                failed += 1

        result = EvalCaseResult(
            run_id=run.id,
            case_id=case.id,
            case_name=case.name,
            passed=case_passed,
            latency_ms=response.latency_ms,
            model_output=response.final_text,
            tool_calls_made=[{"name": c.name, "arguments": c.arguments, "result": c.result} for c in response.tool_calls],
            grading_detail=detail,
            error=response.raw_error,
        )
        session.add(result)
        session.commit()

    run.status = RunStatus.COMPLETED
    run.finished_at = datetime.now(timezone.utc)
    run.passed_cases = passed
    run.failed_cases = failed
    run.error_cases = errored
    run.avg_latency_ms = sum(latencies) / len(latencies) if latencies else None
    session.add(run)
    _log(
        session,
        run.id,
        TelemetryEventType.RUN_FINISHED,
        {"passed": passed, "failed": failed, "errored": errored},
    )
    session.commit()
    session.refresh(run)
    return run
