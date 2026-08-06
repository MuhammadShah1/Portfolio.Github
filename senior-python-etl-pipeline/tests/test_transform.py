from __future__ import annotations

from etl_pipeline.batch import Batch
from etl_pipeline.transform.cleaning import (
    DeduplicateTransformer,
    DerivedFieldsTransformer,
    NullifyEmptyTransformer,
    TrimWhitespaceTransformer,
    TypeCoercionTransformer,
)
from etl_pipeline.transform.validation import ValidationTransformer


class TestTrimWhitespaceTransformer:
    def test_strips_string_fields_only(self) -> None:
        batch = Batch(records=[{"name": "  Widget  ", "qty": 5}])

        result = TrimWhitespaceTransformer().transform(batch)

        assert result.records[0]["name"] == "Widget"
        assert result.records[0]["qty"] == 5


class TestNullifyEmptyTransformer:
    def test_converts_empty_string_to_none_for_listed_fields(self) -> None:
        batch = Batch(records=[{"email": "", "name": ""}])

        result = NullifyEmptyTransformer(fields=["email"]).transform(batch)

        assert result.records[0]["email"] is None
        assert result.records[0]["name"] == ""  # untouched: not in `fields`


class TestTypeCoercionTransformer:
    def test_coerces_configured_fields(self) -> None:
        batch = Batch(
            records=[{"quantity": "3", "unit_price": "9.99", "order_date": "2026-01-01"}]
        )
        transformer = TypeCoercionTransformer(
            int_fields=["quantity"], float_fields=["unit_price"], date_field="order_date"
        )

        result = transformer.transform(batch)

        record = result.records[0]
        assert record["quantity"] == 3
        assert record["unit_price"] == 9.99
        assert record["order_date"].isoformat() == "2026-01-01"

    def test_quarantines_uncoercible_rows_instead_of_raising(self) -> None:
        batch = Batch(records=[{"quantity": "not-a-number"}])
        transformer = TypeCoercionTransformer(int_fields=["quantity"])

        result = transformer.transform(batch)

        assert result.records == []
        assert len(result.errors) == 1
        assert "quantity" in result.errors[0].record


class TestDeduplicateTransformer:
    def test_drops_repeated_keys_and_quarantines_them(self) -> None:
        batch = Batch(
            records=[
                {"order_id": "1", "v": "a"},
                {"order_id": "2", "v": "b"},
                {"order_id": "1", "v": "c"},
            ]
        )

        result = DeduplicateTransformer(key_field="order_id").transform(batch)

        assert [r["order_id"] for r in result.records] == ["1", "2"]
        assert len(result.errors) == 1
        assert "duplicate" in result.errors[0].reason


class TestDerivedFieldsTransformer:
    def test_computes_revenue_and_defaults_currency(self) -> None:
        batch = Batch(records=[{"quantity": 3, "unit_price": 2.5}])

        result = DerivedFieldsTransformer().transform(batch)

        assert result.records[0]["revenue"] == 7.5
        assert result.records[0]["currency"] == "USD"

    def test_uppercases_existing_currency(self) -> None:
        batch = Batch(records=[{"quantity": 1, "unit_price": 1, "currency": "gbp"}])

        result = DerivedFieldsTransformer().transform(batch)

        assert result.records[0]["currency"] == "GBP"


class TestValidationTransformer:
    def test_passes_through_valid_records(self, valid_record: dict) -> None:
        batch = Batch(records=[valid_record])

        result = ValidationTransformer().transform(batch)

        assert len(result.records) == 1
        assert result.errors == []

    def test_quarantines_records_failing_schema(self, valid_record: dict) -> None:
        invalid = {**valid_record, "quantity": -5}
        batch = Batch(records=[invalid])

        result = ValidationTransformer().transform(batch)

        assert result.records == []
        assert len(result.errors) == 1

    def test_quarantines_invalid_email(self, valid_record: dict) -> None:
        invalid = {**valid_record, "customer_email": "not-an-email"}
        batch = Batch(records=[invalid])

        result = ValidationTransformer().transform(batch)

        assert result.records == []
        assert len(result.errors) == 1

    def test_allows_missing_optional_email(self, valid_record: dict) -> None:
        record = {**valid_record}
        record.pop("customer_email")
        batch = Batch(records=[record])

        result = ValidationTransformer().transform(batch)

        assert len(result.records) == 1
        assert result.records[0]["customer_email"] is None
