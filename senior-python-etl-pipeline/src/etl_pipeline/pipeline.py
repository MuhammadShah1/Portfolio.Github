"""Pipeline orchestrator: wires extractor -> transformers -> loaders together."""

from __future__ import annotations

import csv
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

from etl_pipeline.batch import Batch, QuarantinedRecord
from etl_pipeline.config import PipelineConfig, load_pipeline_config
from etl_pipeline.exceptions import PipelineError
from etl_pipeline.extract.base import Extractor, extractor_registry
from etl_pipeline.load.base import Loader, LoadResult, loader_registry
from etl_pipeline.transform.base import Transformer, transformer_registry

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Summary of a completed (or failed) pipeline run."""

    name: str
    rows_extracted: int
    rows_loaded: int
    rows_quarantined: int
    duration_seconds: float
    load_results: list[LoadResult] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return self.rows_loaded > 0 or self.rows_extracted == 0


class Pipeline:
    """Runs one extractor, a chain of transformers, then one or more loaders."""

    def __init__(
        self,
        name: str,
        extractor: Extractor,
        transformers: list[Transformer],
        loaders: list[Loader],
        quarantine_path: str | Path | None = None,
    ) -> None:
        self.name = name
        self.extractor = extractor
        self.transformers = transformers
        self.loaders = loaders
        self.quarantine_path = Path(quarantine_path) if quarantine_path else None

    @classmethod
    def from_config(cls, config: PipelineConfig) -> Pipeline:
        extractor = extractor_registry.create(config.extractor.type, **config.extractor.params)
        transformers = [
            transformer_registry.create(t.type, **t.params) for t in config.transformers
        ]
        loaders = [
            loader_registry.create(loader.type, **loader.params) for loader in config.loaders
        ]
        return cls(
            name=config.name,
            extractor=extractor,
            transformers=transformers,
            loaders=loaders,
            quarantine_path=config.quarantine.path,
        )

    @classmethod
    def from_config_file(cls, path: str | Path) -> Pipeline:
        return cls.from_config(load_pipeline_config(path))

    def run(self) -> PipelineResult:
        start = time.monotonic()
        logger.info("Starting pipeline '%s'", self.name)

        try:
            raw_records = self.extractor.extract()
        except Exception as exc:
            raise PipelineError(f"Pipeline '{self.name}' failed during extraction: {exc}") from exc

        batch = Batch(records=raw_records)
        for transformer in self.transformers:
            try:
                batch = transformer.transform(batch)
            except Exception as exc:
                raise PipelineError(
                    f"Pipeline '{self.name}' failed in transformer "
                    f"{type(transformer).__name__}: {exc}"
                ) from exc

        if batch.errors:
            logger.warning("%d record(s) quarantined during transform", len(batch.errors))
            self._write_quarantine(batch.errors)

        load_results: list[LoadResult] = []
        for loader in self.loaders:
            try:
                load_results.append(loader.load(batch.records))
            except Exception as exc:
                raise PipelineError(
                    f"Pipeline '{self.name}' failed in loader {type(loader).__name__}: {exc}"
                ) from exc

        duration = time.monotonic() - start
        rows_loaded = load_results[0].rows_written if load_results else 0
        result = PipelineResult(
            name=self.name,
            rows_extracted=len(raw_records),
            rows_loaded=rows_loaded,
            rows_quarantined=len(batch.errors),
            duration_seconds=round(duration, 3),
            load_results=load_results,
        )
        logger.info(
            "Pipeline '%s' finished in %.3fs: extracted=%d loaded=%d quarantined=%d",
            self.name,
            duration,
            result.rows_extracted,
            result.rows_loaded,
            result.rows_quarantined,
        )
        return result

    def _write_quarantine(self, errors: list[QuarantinedRecord]) -> None:
        if self.quarantine_path is None:
            return

        self.quarantine_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames: list[str] = []
        for err in errors:
            for key in err.record:
                if key not in fieldnames:
                    fieldnames.append(key)
        fieldnames.append("_quarantine_reason")

        with self.quarantine_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for err in errors:
                row = dict(err.record)
                row["_quarantine_reason"] = err.reason
                writer.writerow(row)

        logger.info("Wrote %d quarantined record(s) to %s", len(errors), self.quarantine_path)
