from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.config import get_settings
from app.db import get_session
from app.eval.runner import run_suite
from app.models import EvalCase, EvalCaseResult, EvalRun, EvalSuite
from app.providers.factory import get_provider
from app.schemas import (
    CreateEvalRunRequest,
    EvalCaseRead,
    EvalCaseResultRead,
    EvalRunDetailRead,
    EvalRunRead,
    EvalSuiteRead,
)

router = APIRouter(prefix="/api", tags=["eval"])


@router.get("/suites", response_model=list[EvalSuiteRead])
def list_suites(session: Session = Depends(get_session)) -> list[EvalSuiteRead]:
    suites = session.exec(select(EvalSuite)).all()
    out = []
    for suite in suites:
        count = len(session.exec(select(EvalCase).where(EvalCase.suite_id == suite.id)).all())
        out.append(
            EvalSuiteRead(
                id=suite.id, slug=suite.slug, name=suite.name, description=suite.description, case_count=count
            )
        )
    return out


@router.get("/suites/{slug}/cases", response_model=list[EvalCaseRead])
def list_suite_cases(slug: str, session: Session = Depends(get_session)) -> list[EvalCaseRead]:
    suite = session.exec(select(EvalSuite).where(EvalSuite.slug == slug)).first()
    if suite is None:
        raise HTTPException(status_code=404, detail=f"suite '{slug}' not found")
    cases = session.exec(select(EvalCase).where(EvalCase.suite_id == suite.id)).all()
    return [
        EvalCaseRead(id=c.id, name=c.name, prompt=c.prompt, tags=c.tags, grading_type=c.grading_type)
        for c in cases
    ]


@router.post("/eval-runs", response_model=EvalRunRead)
def create_eval_run(req: CreateEvalRunRequest, session: Session = Depends(get_session)) -> EvalRunRead:
    suite = session.exec(select(EvalSuite).where(EvalSuite.slug == req.suite_slug)).first()
    if suite is None:
        raise HTTPException(status_code=404, detail=f"suite '{req.suite_slug}' not found")

    try:
        provider = get_provider(req.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    settings = get_settings()
    run = run_suite(session, suite, provider, settings.max_tool_iterations)
    return EvalRunRead(
        id=run.id,
        suite_id=run.suite_id,
        suite_name=suite.name,
        provider=run.provider,
        model=run.model,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        total_cases=run.total_cases,
        passed_cases=run.passed_cases,
        failed_cases=run.failed_cases,
        error_cases=run.error_cases,
        avg_latency_ms=run.avg_latency_ms,
    )


@router.get("/eval-runs", response_model=list[EvalRunRead])
def list_eval_runs(session: Session = Depends(get_session)) -> list[EvalRunRead]:
    runs = session.exec(select(EvalRun).order_by(EvalRun.started_at.desc())).all()
    out = []
    for run in runs:
        suite = session.get(EvalSuite, run.suite_id)
        out.append(
            EvalRunRead(
                id=run.id,
                suite_id=run.suite_id,
                suite_name=suite.name if suite else "unknown",
                provider=run.provider,
                model=run.model,
                status=run.status,
                started_at=run.started_at,
                finished_at=run.finished_at,
                total_cases=run.total_cases,
                passed_cases=run.passed_cases,
                failed_cases=run.failed_cases,
                error_cases=run.error_cases,
                avg_latency_ms=run.avg_latency_ms,
            )
        )
    return out


@router.get("/eval-runs/{run_id}", response_model=EvalRunDetailRead)
def get_eval_run(run_id: int, session: Session = Depends(get_session)) -> EvalRunDetailRead:
    run = session.get(EvalRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"run {run_id} not found")
    suite = session.get(EvalSuite, run.suite_id)
    results = session.exec(select(EvalCaseResult).where(EvalCaseResult.run_id == run_id)).all()

    return EvalRunDetailRead(
        id=run.id,
        suite_id=run.suite_id,
        suite_name=suite.name if suite else "unknown",
        provider=run.provider,
        model=run.model,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        total_cases=run.total_cases,
        passed_cases=run.passed_cases,
        failed_cases=run.failed_cases,
        error_cases=run.error_cases,
        avg_latency_ms=run.avg_latency_ms,
        results=[
            EvalCaseResultRead(
                id=r.id,
                case_id=r.case_id,
                case_name=r.case_name,
                passed=r.passed,
                latency_ms=r.latency_ms,
                model_output=r.model_output,
                tool_calls_made=r.tool_calls_made,
                grading_detail=r.grading_detail,
                error=r.error,
            )
            for r in results
        ],
    )
