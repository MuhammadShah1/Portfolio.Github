"""Shared telemetry sink used outside of eval runs (e.g. the chat playground),
so ad-hoc interactions are traceable the same way eval runs are."""

from typing import Any

from sqlmodel import Session

from app.models import TelemetryEvent, TelemetryEventType


def log_event(
    session: Session,
    event_type: TelemetryEventType,
    payload: dict[str, Any],
    *,
    run_id: int | None = None,
    case_result_id: int | None = None,
    latency_ms: float | None = None,
    commit: bool = True,
) -> TelemetryEvent:
    event = TelemetryEvent(
        run_id=run_id,
        case_result_id=case_result_id,
        event_type=event_type,
        payload=payload,
        latency_ms=latency_ms,
    )
    session.add(event)
    if commit:
        session.commit()
        session.refresh(event)
    return event
