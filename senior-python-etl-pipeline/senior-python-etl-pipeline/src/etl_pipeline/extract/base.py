"""Extractor protocol and registry."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from etl_pipeline.registry import Registry


@runtime_checkable
class Extractor(Protocol):
    """Anything that can produce a list of raw records."""

    def extract(self) -> list[dict[str, Any]]: ...


extractor_registry: Registry[Extractor] = Registry("extractor")
