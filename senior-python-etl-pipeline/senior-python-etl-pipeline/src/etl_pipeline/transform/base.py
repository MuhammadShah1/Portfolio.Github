"""Transformer protocol and registry."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from etl_pipeline.batch import Batch
from etl_pipeline.registry import Registry


@runtime_checkable
class Transformer(Protocol):
    """Anything that maps one Batch to another."""

    def transform(self, batch: Batch) -> Batch: ...


transformer_registry: Registry[Transformer] = Registry("transformer")
