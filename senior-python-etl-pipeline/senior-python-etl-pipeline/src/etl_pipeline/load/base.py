"""Loader protocol and registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from etl_pipeline.registry import Registry


@dataclass
class LoadResult:
    """Outcome of a single loader run."""

    destination: str
    rows_written: int


@runtime_checkable
class Loader(Protocol):
    """Anything that persists a list of records somewhere."""

    def load(self, records: list[dict[str, Any]]) -> LoadResult: ...


loader_registry: Registry[Loader] = Registry("loader")
