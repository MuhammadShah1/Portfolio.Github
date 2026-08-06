from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.config import get_settings
from app.db import get_session
from app.models import TelemetryEventType
from app.providers.factory import get_provider
from app.schemas import ChatMessageIn, ChatResponse, ChatTurn
from app.telemetry import log_event
from app.tools import default_registry

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatMessageIn, session: Session = Depends(get_session)) -> ChatResponse:
    """Interactive playground endpoint: exercises the same provider + tool
    scaffolding as the eval harness, but for a single ad-hoc message, so you
    can watch tool calls happen in real time in the UI."""
    try:
        provider = get_provider(req.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    settings = get_settings()
    log_event(session, TelemetryEventType.LLM_REQUEST, {"message": req.message, "source": "chat"})

    response = provider.run(
        req.message,
        system_prompt=req.system_prompt,
        tools=default_registry,
        max_iterations=settings.max_tool_iterations,
    )

    log_event(
        session,
        TelemetryEventType.LLM_RESPONSE,
        {"final_text": response.final_text, "error": response.raw_error, "source": "chat"},
        latency_ms=response.latency_ms,
    )
    for call in response.tool_calls:
        log_event(
            session,
            TelemetryEventType.TOOL_CALL,
            {"tool": call.name, "arguments": call.arguments, "result": call.result, "source": "chat"},
        )

    if response.raw_error:
        raise HTTPException(status_code=502, detail=response.raw_error)

    return ChatResponse(
        turns=[
            ChatTurn(
                role=t.role,
                content=t.content,
                tool_calls=[{"name": c.name, "arguments": c.arguments, "result": c.result} for c in t.tool_calls],
            )
            for t in response.turns
        ],
        final_text=response.final_text,
        latency_ms=response.latency_ms,
        provider=response.provider,
        model=response.model,
    )
