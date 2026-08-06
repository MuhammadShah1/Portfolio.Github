from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from etl_pipeline.exceptions import ExtractionError
from etl_pipeline.extract.api_extractor import ApiExtractor
from etl_pipeline.extract.csv_extractor import CsvExtractor


class TestCsvExtractor:
    def test_extracts_all_rows_as_dicts(self, sample_csv: Path) -> None:
        records = CsvExtractor(path=str(sample_csv)).extract()

        assert len(records) == 2
        assert records[0]["order_id"] == "1"
        assert records[0]["product"] == "Widget"

    def test_missing_file_raises_extraction_error(self, tmp_path: Path) -> None:
        missing = tmp_path / "does_not_exist.csv"

        with pytest.raises(ExtractionError, match="not found"):
            CsvExtractor(path=str(missing)).extract()


class TestApiExtractor:
    def _mock_response(self, payload: dict) -> Mock:
        response = Mock()
        response.json.return_value = payload
        response.raise_for_status.return_value = None
        return response

    def test_extracts_single_page(self) -> None:
        with patch("etl_pipeline.extract.api_extractor.requests.get") as mock_get:
            mock_get.return_value = self._mock_response(
                {"results": [{"id": 1}, {"id": 2}], "next_page": None}
            )
            extractor = ApiExtractor(url="https://api.example.com/items")

            records = extractor.extract()

        assert records == [{"id": 1}, {"id": 2}]
        mock_get.assert_called_once()

    def test_follows_pagination(self) -> None:
        responses = [
            self._mock_response({"results": [{"id": 1}], "next_page": 2}),
            self._mock_response({"results": [{"id": 2}], "next_page": None}),
        ]
        with patch("etl_pipeline.extract.api_extractor.requests.get", side_effect=responses):
            records = ApiExtractor(url="https://api.example.com/items").extract()

        assert records == [{"id": 1}, {"id": 2}]

    def test_retries_on_transient_network_error_then_succeeds(self) -> None:
        ok_response = self._mock_response({"results": [{"id": 1}], "next_page": None})
        with patch(
            "etl_pipeline.extract.api_extractor.requests.get",
            side_effect=[requests.ConnectionError("boom"), ok_response],
        ):
            extractor = ApiExtractor(
                url="https://api.example.com/items", max_attempts=2, retry_base_delay=0.01
            )
            records = extractor.extract()

        assert records == [{"id": 1}]

    def test_raises_extraction_error_after_retries_exhausted(self) -> None:
        with patch(
            "etl_pipeline.extract.api_extractor.requests.get",
            side_effect=requests.ConnectionError("boom"),
        ):
            extractor = ApiExtractor(
                url="https://api.example.com/items", max_attempts=2, retry_base_delay=0.01
            )

            with pytest.raises(ExtractionError):
                extractor.extract()

    def test_unexpected_results_shape_raises_extraction_error(self) -> None:
        with patch("etl_pipeline.extract.api_extractor.requests.get") as mock_get:
            mock_get.return_value = self._mock_response(
                {"results": "not-a-list", "next_page": None}
            )

            with pytest.raises(ExtractionError, match="Expected list"):
                ApiExtractor(url="https://api.example.com/items").extract()
