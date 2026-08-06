"""Schema validation transformer backed by Pydantic.

Invalid records are quarantined (moved to ``batch.errors`` with the
validation error message) instead of failing the whole run -- this is the
data-quality gate of the pipeline.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from pydantic import BaseModel, EmailStr, Field, ValidationError

from etl_pipeline.batch import Batch, QuarantinedRecord
from etl_pipeline.transform.base import transformer_registry


class SalesRecord(BaseModel):
    """Validated shape of a single sales transaction."""

    order_id: str = Field(min_length=1)
    product: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)
    revenue: float = Field(ge=0)
    order_date: dt.date
    currency: str = Field(min_length=3, max_length=3)
    customer_email: EmailStr | None = None


@transformer_registry.register("validate")
class ValidationTransformer:
    """Validates each record against a Pydantic model, quarantining failures."""

    def __init__(self, model: type[BaseModel] = SalesRecord) -> None:
        self.model = model

    def transform(self, batch: Batch) -> Batch:
        valid: list[dict[str, Any]] = []
        for record in batch.records:
            try:
                validated = self.model.model_validate(record)
            except ValidationError as exc:
                batch.errors.append(
                    QuarantinedRecord(record=record, reason=exc.errors()[0]["msg"])
                )
                continue
            valid.append(validated.model_dump())
        batch.records = valid
        return batch
