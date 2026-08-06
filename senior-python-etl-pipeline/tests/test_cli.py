from __future__ import annotations

import shutil
from pathlib import Path

import yaml
from typer.testing import CliRunner

from etl_pipeline.cli import app

REPO_ROOT = Path(__file__).parent.parent
SAMPLE_CSV = REPO_ROOT / "data" / "sample" / "sales_sample.csv"

runner = CliRunner()


def _build_config(tmp_path: Path) -> Path:
    csv_path = tmp_path / "sales.csv"
    shutil.copy(SAMPLE_CSV, csv_path)
    config = {
        "name": "cli_test_pipeline",
        "extractor": {"type": "csv", "params": {"path": str(csv_path)}},
        "transformers": [
            {
                "type": "type_coercion",
                "params": {"int_fields": ["quantity"], "float_fields": ["unit_price"]},
            },
            {"type": "derived_fields"},
        ],
        "loaders": [
            {"type": "sqlite", "params": {"db_path": str(tmp_path / "out.db"), "table": "sales"}}
        ],
    }
    config_path = tmp_path / "pipeline.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return config_path


def test_run_command_succeeds_and_prints_summary(tmp_path: Path) -> None:
    config_path = _build_config(tmp_path)

    result = runner.invoke(app, ["run", "--config", str(config_path)])

    assert result.exit_code == 0
    assert "cli_test_pipeline" in result.output
    assert "extracted=" in result.output


def test_run_command_fails_gracefully_on_missing_config(tmp_path: Path) -> None:
    result = runner.invoke(app, ["run", "--config", str(tmp_path / "missing.yaml")])

    assert result.exit_code == 1
    assert "Pipeline failed" in result.output


def test_validate_command_reports_component_counts(tmp_path: Path) -> None:
    config_path = _build_config(tmp_path)

    result = runner.invoke(app, ["validate", "--config", str(config_path)])

    assert result.exit_code == 0
    assert "cli_test_pipeline" in result.output
    assert "is valid" in result.output


def test_validate_command_fails_on_bad_config(tmp_path: Path) -> None:
    result = runner.invoke(app, ["validate", "--config", str(tmp_path / "missing.yaml")])

    assert result.exit_code == 1
    assert "Invalid config" in result.output
