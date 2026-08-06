from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.eval.loader import load_all_suites

SUITES_DIR = Path(__file__).resolve().parent.parent / "eval_suites"


@pytest.fixture()
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


@pytest.fixture()
def loaded_session(session):
    load_all_suites(session, SUITES_DIR)
    return session
