from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from etl_pipeline.load.parquet_loader import ParquetLoader
from etl_pipeline.load.sqlite_loader import SqliteLoader


class TestSqliteLoader:
    def test_writes_records_to_table(self, tmp_path: Path) -> None:
        db_path = tmp_path / "out.db"
        loader = SqliteLoader(db_path=str(db_path), table="sales")

        result = loader.load([{"order_id": "1", "revenue": 20.0}])

        assert result.rows_written == 1
        with sqlite3.connect(db_path) as conn:
            rows = conn.execute("SELECT order_id, revenue FROM sales").fetchall()
        assert rows == [("1", 20.0)]

    def test_replace_mode_overwrites_previous_run(self, tmp_path: Path) -> None:
        db_path = tmp_path / "out.db"
        loader = SqliteLoader(db_path=str(db_path), table="sales")
        loader.load([{"order_id": "1"}])

        loader.load([{"order_id": "2"}])

        with sqlite3.connect(db_path) as conn:
            rows = conn.execute("SELECT order_id FROM sales").fetchall()
        assert rows == [("2",)]

    def test_empty_records_skips_write_without_error(self, tmp_path: Path) -> None:
        db_path = tmp_path / "out.db"
        loader = SqliteLoader(db_path=str(db_path), table="sales")

        result = loader.load([])

        assert result.rows_written == 0


class TestParquetLoader:
    def test_writes_records_readable_by_pandas(self, tmp_path: Path) -> None:
        out_path = tmp_path / "out.parquet"
        loader = ParquetLoader(path=str(out_path))

        result = loader.load([{"order_id": "1", "revenue": 20.0}])

        assert result.rows_written == 1
        df = pd.read_parquet(out_path)
        assert df.iloc[0]["order_id"] == "1"

    def test_empty_records_skips_write_without_error(self, tmp_path: Path) -> None:
        out_path = tmp_path / "out.parquet"
        loader = ParquetLoader(path=str(out_path))

        result = loader.load([])

        assert result.rows_written == 0
        assert not out_path.exists()
