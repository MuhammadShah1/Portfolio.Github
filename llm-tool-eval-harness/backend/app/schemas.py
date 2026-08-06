from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models import GradingType, RunStatus, TelemetryEventType


class _AllowsModelField(BaseModel):
    """Base for schemas with a `model`/`model_*` field, which pydantic
    otherwise treats as a protected namespace reserved for its own use."""

    model_config = ConfigDict(protected_namespaces=())


class EvalCaseRead(BaseModel):
    id: int
    name: str
    prompt: str
    tags: list[str]
    grading_type: GradingType


class EvalSuiteRead(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    case_count: int


class EvalCaseResultRead(_AllowsModelField):
    id: int
    case_id: int
    case_name: str
    passed: bool
    latency_ms: float
    model_output: str
    tool_calls_made: list[dict[str, Any]]
    grading_detail: dict[str, Any]
    error: str | None


class EvalRunRead(_AllowsModelField):
    id: int
    suite_id: int
    suite_name: str
    provider: str
    model: str
    status: RunStatus
    started_at: datetime
    finished_at: datetime | None
    total_cases: int
    passed_cases: int
    failed_cases: int
    error_cases: int
    avg_latency_ms: float | None


class EvalRunDetailRead(EvalRunRead):
    results: list[EvalCaseResultRead]


class CreateEvalRunRequest(BaseModel):
    suite_slug: str
    provider: str = "auto"  # "auto" | "anthropic" | "mock"


class TelemetryEventRead(BaseModel):
    id: int
    run_id: int | None
    case_result_id: int | None
    event_type: TelemetryEventType
    payload: dict[str, Any]
    latency_ms: float | None
    created_at: datetime


class ToolSchemaRead(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]


class ChatMessageIn(BaseModel):
    message: str
    system_prompt: str | None = None
    provider: str = "auto"


class ChatTurn(BaseModel):
    role: str
    content: str
    tool_calls: list[dict[str, Any]] = []


class ChatResponse(_AllowsModelField):
    turns: list[ChatTurn]
    final_text: str
    latency_ms: float
    provider: str
    model: str
