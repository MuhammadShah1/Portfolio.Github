"""Exception hierarchy for the ETL pipeline."""

from __future__ import annotations


class PipelineError(Exception):
    """Base class for all pipeline errors."""


class ExtractionError(PipelineError):
    """Raised when an extractor fails to retrieve data after retries."""


class TransformationError(PipelineError):
    """Raised when a transformer cannot process a batch."""


class LoadError(PipelineError):
    """Raised when a loader fails to persist data."""


class ConfigError(PipelineError):
    """Raised when the pipeline configuration is invalid."""


class ComponentNotFoundError(ConfigError):
    """Raised when a config references an unregistered component type."""
