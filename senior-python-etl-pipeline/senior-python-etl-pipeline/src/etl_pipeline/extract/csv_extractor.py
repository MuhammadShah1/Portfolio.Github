"""Extractor that reads records from a local CSV file."""

from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any

from etl_pipeline.exceptions import ExtractionError
from etl_pipeline.extract.base import extractor_registry

logger = logging.getLogger(__name__)


@extractor_registry.register("csv")
class CsvExtractor:
    """Reads a CSV file into a list of dicts, one per row."""

    def __init__(self, path: str, encoding: str = "utf-8") -> None:
        self.path = Path(path)
        self.encoding = encoding

    def extract(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            raise ExtractionError(f"CSV source not found: {self.path}")

        logger.info("Extracting records from CSV: %s", self.path)
        with self.path.open(newline="", encoding=self.encoding) as fh:
            reader = csv.DictReader(fh)
            records = [dict(row) for row in reader]

        logger.info("Extracted %d record(s) from %s", len(records), self.path)
        return records
