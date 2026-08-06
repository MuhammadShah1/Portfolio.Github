from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest
import yaml

from etl_pipeline.config import load_pipeline_config
from etl_pipeline.exceptions import ComponentNotFoundError, ConfigError, PipelineError
from etl_pipeline.pipeline import Pipeline

REPO_ROOT = Path(__file__).parent.parent
SAMPLE_CSV = REPO_ROOT / "data" / "sample" / "sales_sample.csv"


def _build_config(tmp_path: Path) -> Path:
    csv_path = tmp_path / "sales.csv"
    shutil.copy(SAMPLE_CSV, csv_path)

    config = {
        "name": "test_sales_pipeline",
        "extractor": {"type": "csv", "params": {"path": str(csv_path)}},
        "transformers": [
            {"type": "trim_whitespace"},
            {"type": "nullify_empty", "params": {"fields": ["customer_email"]}},
            {
                "type": "type_coercion",
                "params": {
                    "int_fields": ["quantity"],
                    "float_fields": ["unit_price"],
                    "date_field": "order_date",
                    "date_format": "%Y-%m-%d",
                },
            },
            {"type": "deduplicate", "params": {"key_field": "order_id"}},
            {"type": "derived_fields"},
            {"type": "validate"},
        ],
        "quarantine": {"path": str(tmp_path / "quarantine.csv")},
        "loaders": [
            {
                "type": "sqlite",
                "params": {"db_path": str(tmp_path / "sales.db"), "table": "sales"},
            },
            {"type": "parquet", "params": {"path": str(tmp_path / "sales.parquet")}},
        ],
    }

    config_path = tmp_path / "pipeline.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return config_path


class TestPipelineIntegration:
    def test_end_to_end_run_produces_expected_counts(self, tmp_path: Path) -> None:
        config_path = _build_config(tmp_path)
        pipeline = Pipeline.from_config_file(config_path)

        result = pipeline.run()

        assert result.rows_extracted == 10
        assert result.rows_loaded == 5
        assert result.rows_quarantined == 5
        assert result.success

    def test_end_to_end_run_writes_all_outputs(self, tmp_path: Path) -> None:
        config_path = _build_config(tmp_path)
        pipeline = Pipeline.from_config_file(config_path)

        pipeline.run()

        with sqlite3.connect(tmp_path / "sales.db") as conn:
            count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        assert count == 5
        assert (tmp_path / "sales.parquet").exists()
        assert (tmp_path / "quarantine.csv").exists()

        quarantine_text = (tmp_path / "quarantine.csv").read_text(encoding="utf-8")
        assert quarantine_text.count("\n") == 6  # header + 5 quarantined rows

    def test_unknown_component_type_raises_before_running(self, tmp_path: Path) -> None:
        config_path = _build_config(tmp_path)
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        raw["extractor"]["type"] = "does-not-exist"
        config_path.write_text(yaml.safe_dump(raw), encoding="utf-8")

        with pytest.raises(ComponentNotFoundError):
            Pipeline.from_config_file(config_path)

    def test_extractor_failure_raises_pipeline_error(self, tmp_path: Path) -> None:
        config_path = _build_config(tmp_path)
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        raw["extractor"]["params"]["path"] = str(tmp_path / "missing.csv")
        config_path.write_text(yaml.safe_dump(raw), encoding="utf-8")

        pipeline = Pipeline.from_config_file(config_path)
        with pytest.raises(PipelineError, match="extraction"):
            pipeline.run()


class TestLoadPipelineConfig:
    def test_missing_file_raises_config_error(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError, match="not found"):
            load_pipeline_config(tmp_path / "missing.yaml")

    def test_invalid_yaml_shape_raises_config_error(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text("name: only_a_name\n", encoding="utf-8")

        with pytest.raises(ConfigError):
            load_pipeline_config(bad)

    def test_sample_config_in_repo_is_valid(self) -> None:
        config = load_pipeline_config(REPO_ROOT / "configs" / "sample_pipeline.yaml")

        assert config.name == "daily_sales_pipeline"
        assert config.extractor.type == "csv"
        assert len(config.loaders) == 2
