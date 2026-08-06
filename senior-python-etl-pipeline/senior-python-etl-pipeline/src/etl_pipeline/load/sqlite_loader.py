"""Loader that upserts records into a SQLite table via pandas."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from etl_pipeline.load.base import LoadResult, loader_registry

logger = logging.getLogger(__name__)


@loader_registry.register("sqlite")
class SqliteLoader:
    """Writes records to a SQLite table, replacing its contents each run."""

    def __init__(self, db_path: str, table: str, if_exists: str = "replace") -> None:
        self.db_path = Path(db_path)
        self.table = table
        self.if_exists = if_exists

    def load(self, records: list[dict[str, Any]]) -> LoadResult:
        if not records:
            logger.warning("No records to load into sqlite table '%s'; skipping write", self.table)
            return LoadResult(destination=f"sqlite:{self.db_path}#{self.table}", rows_written=0)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        df = pd.DataFrame.from_records(records)

        with sqlite3.connect(self.db_path) as conn:
            df.to_sql(self.table, conn, if_exists=self.if_exists, index=False)

        logger.info(
            "Loaded %d row(s) into sqlite table '%s' (%s)", len(df), self.table, self.db_path
        )
        return LoadResult(destination=f"sqlite:{self.db_path}#{self.table}", rows_written=len(df))
