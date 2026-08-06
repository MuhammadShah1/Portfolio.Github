"""Extractors: turn an external source into a list of raw dict records."""

from etl_pipeline.extract.api_extractor import ApiExtractor
from etl_pipeline.extract.base import Extractor, extractor_registry
from etl_pipeline.extract.csv_extractor import CsvExtractor

__all__ = ["ApiExtractor", "CsvExtractor", "Extractor", "extractor_registry"]
