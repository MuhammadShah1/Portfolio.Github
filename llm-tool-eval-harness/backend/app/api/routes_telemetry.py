from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.db import get_session
from app.models import TelemetryEvent
from app.schemas import TelemetryEventRead

router = APIRouter(prefix="/api", tags=["telemetry"])


@router.get("/telemetry", response_model=list[TelemetryEventRead])
def list_telemetry(
    run_id: int | None = None,
    limit: int = 200,
    session: Session = Depends(get_session),
) -> list[TelemetryEventRead]:
    query = select(TelemetryEvent).order_by(TelemetryEvent.created_at.desc()).limit(limit)
    if run_id is not None:
        query = select(TelemetryEvent).where(TelemetryEvent.run_id == run_id).order_by(TelemetryEvent.created_at)
    events = session.exec(query).all()
    return [
        TelemetryEventRead(
            id=e.id,
            run_id=e.run_id,
            case_result_id=e.case_result_id,
            event_type=e.event_type,
            payload=e.payload,
            latency_ms=e.latency_ms,
            created_at=e.created_at,
        )
        for e in events
    ]
