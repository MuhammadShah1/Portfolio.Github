"""Loaders: persist a batch of clean records to a destination."""

from etl_pipeline.load.base import Loader, LoadResult, loader_registry
from etl_pipeline.load.parquet_loader import ParquetLoader
from etl_pipeline.load.sqlite_loader import SqliteLoader

__all__ = ["LoadResult", "Loader", "ParquetLoader", "SqliteLoader", "loader_registry"]
