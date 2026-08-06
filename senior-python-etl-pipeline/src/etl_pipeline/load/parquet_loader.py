"""Loader that writes records to a Parquet file."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

from etl_pipeline.load.base import LoadResult, loader_registry

logger = logging.getLogger(__name__)


@loader_registry.register("parquet")
class ParquetLoader:
    """Writes records to a Parquet file using pyarrow."""

    def __init__(self, path: str, compression: str = "snappy") -> None:
        self.path = Path(path)
        self.compression = compression

    def load(self, records: list[dict[str, Any]]) -> LoadResult:
        if not records:
            logger.warning("No records to load into %s; skipping write", self.path)
            return LoadResult(destination=f"parquet:{self.path}", rows_written=0)

        self.path.parent.mkdir(parents=True, exist_ok=True)
        df = pd.DataFrame.from_records(records)
        df.to_parquet(self.path, engine="pyarrow", compression=self.compression, index=False)

        logger.info("Loaded %d row(s) into %s", len(df), self.path)
        return LoadResult(destination=f"parquet:{self.path}", rows_written=len(df))
