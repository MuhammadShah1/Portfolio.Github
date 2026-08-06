"""Data model for the eval harness.

EvalSuite -> EvalCase (1:N, test definitions loaded from YAML)
EvalRun   -> EvalCaseResult (1:N, one row per case per run)
TelemetryEvent is an append-only trace log keyed to a run and/or case result,
used for latency/error analysis independent of pass/fail grading.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GradingType(str, Enum):
    TOOL_CALL_MATCH = "tool_call_match"
    OUTPUT_CONTAINS = "output_contains"
    OUTPUT_JSON_SCHEMA = "output_json_schema"
    RUBRIC_KEYWORDS = "rubric_keywords"


class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EvalSuite(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)
    name: str
    description: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class EvalCase(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    suite_id: int = Field(foreign_key="evalsuite.id", index=True)
    name: str
    prompt: str
    system_prompt: str | None = None
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    grading_type: GradingType
    # Grader-specific config, e.g. {"tool": "calculator", "args": {"expression": "12*7"}}
    grading_config: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))


class EvalRun(SQLModel, table=True):
    model_config = {"protected_namespaces": ()}  # allow the `model` field name below

    id: int | None = Field(default=None, primary_key=True)
    suite_id: int = Field(foreign_key="evalsuite.id", index=True)
    provider: str
    model: str
    status: RunStatus = RunStatus.PENDING

    started_at: datetime = Field(default_factory=utcnow)
    finished_at: datetime | None = None

    total_cases: int = 0
    passed_cases: int = 0
    failed_cases: int = 0
    error_cases: int = 0
    avg_latency_ms: float | None = None


class EvalCaseResult(SQLModel, table=True):
    model_config = {"protected_namespaces": ()}  # allow the `model_output` field name below

    id: int | None = Field(default=None, primary_key=True)
    run_id: int = Field(foreign_key="evalrun.id", index=True)
    case_id: int = Field(foreign_key="evalcase.id", index=True)
    case_name: str

    passed: bool
    latency_ms: float
    model_output: str = ""
    tool_calls_made: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    grading_detail: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    error: str | None = None
    created_at: datetime = Field(default_factory=utcnow)


class TelemetryEventType(str, Enum):
    LLM_REQUEST = "llm_request"
    LLM_RESPONSE = "llm_response"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    RUN_STARTED = "run_started"
    RUN_FINISHED = "run_finished"
    ERROR = "error"


class TelemetryEvent(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    run_id: int | None = Field(default=None, foreign_key="evalrun.id", index=True)
    case_result_id: int | None = Field(default=None, foreign_key="evalcaseresult.id", index=True)
    event_type: TelemetryEventType
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    latency_ms: float | None = None
    created_at: datetime = Field(default_factory=utcnow, index=True)
