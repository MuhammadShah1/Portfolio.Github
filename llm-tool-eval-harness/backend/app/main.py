from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api.routes_chat import router as chat_router
from app.api.routes_eval import router as eval_router
from app.api.routes_telemetry import router as telemetry_router
from app.api.routes_tools import router as tools_router
from app.config import get_settings
from app.db import engine, init_db
from app.eval.loader import load_all_suites

SUITES_DIR = Path(__file__).resolve().parent.parent / "eval_suites"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with Session(engine) as session:
        load_all_suites(session, SUITES_DIR)
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(eval_router)
app.include_router(telemetry_router)
app.include_router(tools_router)
app.include_router(chat_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "provider_mode": "anthropic" if settings.anthropic_api_key else "mock"}
