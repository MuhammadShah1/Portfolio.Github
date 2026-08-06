"""General-purpose, config-driven cleaning transformers."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from etl_pipeline.batch import Batch, QuarantinedRecord
from etl_pipeline.transform.base import transformer_registry

logger = logging.getLogger(__name__)


@transformer_registry.register("trim_whitespace")
class TrimWhitespaceTransformer:
    """Strips leading/trailing whitespace from every string field."""

    def transform(self, batch: Batch) -> Batch:
        for record in batch.records:
            for key, value in record.items():
                if isinstance(value, str):
                    record[key] = value.strip()
        return batch


@transformer_registry.register("type_coercion")
class TypeCoercionTransformer:
    """Coerces raw string fields into numeric/date types.

    Records that fail coercion are quarantined rather than raised, so a
    handful of malformed rows do not abort an otherwise-healthy run.
    """

    def __init__(
        self,
        int_fields: list[str] | None = None,
        float_fields: list[str] | None = None,
        date_field: str | None = None,
        date_format: str = "%Y-%m-%d",
    ) -> None:
        self.int_fields = int_fields or []
        self.float_fields = float_fields or []
        self.date_field = date_field
        self.date_format = date_format

    def transform(self, batch: Batch) -> Batch:
        clean: list[dict[str, Any]] = []
        for record in batch.records:
            try:
                clean.append(self._coerce(record))
            except (ValueError, TypeError) as exc:
                batch.errors.append(QuarantinedRecord(record=record, reason=str(exc)))
        batch.records = clean
        return batch

    def _coerce(self, record: dict[str, Any]) -> dict[str, Any]:
        record = dict(record)
        for field_name in self.int_fields:
            record[field_name] = int(record[field_name])
        for field_name in self.float_fields:
            record[field_name] = float(record[field_name])
        if self.date_field:
            record[self.date_field] = datetime.strptime(
                record[self.date_field], self.date_format
            ).date()
        return record


@transformer_registry.register("nullify_empty")
class NullifyEmptyTransformer:
    """Converts empty-string values in the given fields to ``None``.

    CSV sources represent missing optional values as empty strings; this
    normalizes them before validation so an optional field's "not provided"
    state isn't mistaken for an invalid value.
    """

    def __init__(self, fields: list[str]) -> None:
        self.fields = fields

    def transform(self, batch: Batch) -> Batch:
        for record in batch.records:
            for field_name in self.fields:
                if record.get(field_name) == "":
                    record[field_name] = None
        return batch


@transformer_registry.register("deduplicate")
class DeduplicateTransformer:
    """Drops records with a duplicate value for ``key_field``, keeping the first."""

    def __init__(self, key_field: str) -> None:
        self.key_field = key_field

    def transform(self, batch: Batch) -> Batch:
        seen: set[Any] = set()
        deduped: list[dict[str, Any]] = []
        for record in batch.records:
            key = record.get(self.key_field)
            if key in seen:
                batch.errors.append(
                    QuarantinedRecord(
                        record=record,
                        reason=f"duplicate {self.key_field}={key!r}",
                    )
                )
                continue
            seen.add(key)
            deduped.append(record)
        batch.records = deduped
        return batch


@transformer_registry.register("derived_fields")
class DerivedFieldsTransformer:
    """Adds a ``revenue`` field computed as ``quantity * unit_price``."""

    def transform(self, batch: Batch) -> Batch:
        for record in batch.records:
            record["revenue"] = round(record["quantity"] * record["unit_price"], 2)
            record.setdefault("currency", "USD")
            record["currency"] = str(record["currency"]).upper() or "USD"
        return batch
