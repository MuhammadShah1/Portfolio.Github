"""YAML pipeline configuration, validated with Pydantic."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from etl_pipeline.exceptions import ConfigError


class ComponentConfig(BaseModel):
    """A single named component (extractor/transformer/loader) plus its kwargs."""

    type: str
    params: dict[str, Any] = Field(default_factory=dict)


class QuarantineConfig(BaseModel):
    """Where to write records that fail transformation/validation, if anywhere."""

    path: str | None = None


class PipelineConfig(BaseModel):
    """Full declarative definition of a pipeline run."""

    name: str
    extractor: ComponentConfig
    transformers: list[ComponentConfig] = Field(default_factory=list)
    loaders: list[ComponentConfig] = Field(min_length=1)
    quarantine: QuarantineConfig = Field(default_factory=QuarantineConfig)


def load_pipeline_config(path: str | Path) -> PipelineConfig:
    """Load and validate a pipeline definition from a YAML file."""
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"Pipeline config not found: {config_path}")

    with config_path.open(encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}

    try:
        return PipelineConfig.model_validate(raw)
    except Exception as exc:  # pydantic.ValidationError, yaml errors, etc.
        raise ConfigError(f"Invalid pipeline config at {config_path}: {exc}") from exc
