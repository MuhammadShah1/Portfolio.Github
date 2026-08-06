"""Shared data structures passed between pipeline stages."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class QuarantinedRecord:
    """A record that failed validation, kept alongside the reason it failed."""

    record: dict[str, Any]
    reason: str


@dataclass
class Batch:
    """A unit of work flowing through the transform stage.

    Keeping ``errors`` on the batch (rather than raising on first bad row)
    lets transformers quarantine individual bad records without aborting
    the whole pipeline run -- a common requirement in real-world ETL.
    """

    records: list[dict[str, Any]]
    errors: list[QuarantinedRecord] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.records)
