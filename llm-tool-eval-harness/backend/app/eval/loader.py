"""Loads eval suite definitions from YAML into the database.

Suites are defined as plain YAML so they can be authored and reviewed like
test fixtures, independent of the application code:

    slug: tool_use_basic
    name: Basic tool use
    description: ...
    cases:
      - name: simple_addition
        prompt: "What is 12 + 7?"
        grading_type: tool_call_match
        grading_config: {expect_tool: calculator}
"""

from pathlib import Path

import yaml
from sqlmodel import Session, select

from app.models import EvalCase, EvalSuite


def load_suite_file(session: Session, path: Path) -> EvalSuite:
    data = yaml.safe_load(path.read_text())

    suite = session.exec(select(EvalSuite).where(EvalSuite.slug == data["slug"])).first()
    if suite is None:
        suite = EvalSuite(slug=data["slug"], name=data["name"], description=data.get("description", ""))
        session.add(suite)
        session.commit()
        session.refresh(suite)
    else:
        suite.name = data["name"]
        suite.description = data.get("description", "")
        session.add(suite)
        session.commit()
        # Replace existing cases so re-loading a suite reflects the file exactly.
        existing = session.exec(select(EvalCase).where(EvalCase.suite_id == suite.id)).all()
        for case in existing:
            session.delete(case)
        session.commit()

    for case_data in data["cases"]:
        case = EvalCase(
            suite_id=suite.id,
            name=case_data["name"],
            prompt=case_data["prompt"],
            system_prompt=case_data.get("system_prompt"),
            tags=case_data.get("tags", []),
            grading_type=case_data["grading_type"],
            grading_config=case_data.get("grading_config", {}),
        )
        session.add(case)
    session.commit()
    session.refresh(suite)
    return suite


def load_all_suites(session: Session, suites_dir: Path) -> list[EvalSuite]:
    return [load_suite_file(session, p) for p in sorted(suites_dir.glob("*.yaml"))]
