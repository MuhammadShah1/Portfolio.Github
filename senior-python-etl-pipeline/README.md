# ETL Pipeline

A small, production-style ETL framework in Python. Pipelines are declared in
YAML — an extractor, a chain of transformers, and one or more loaders — and
the framework resolves each step to a concrete class through a plugin
registry, runs the batch through it, and reports what happened.

It's intentionally scoped for moderate-size, batch-oriented data (CSV/API
sources → SQLite/Parquet sinks), not distributed/streaming big-data — the
goal is to show clean architecture and data-quality handling, not to compete
with Spark or Airflow.

## Why this design

- **Config-driven, not code-driven.** Adding a new pipeline is a YAML file,
  not a new Python script. Each component type (`csv`, `api`, `sqlite`, …)
  is registered by name in a small `Registry`, so `Pipeline.from_config`
  can build the whole run graph from a declarative spec.
- **Bad data doesn't kill the run.** Rows that fail type coercion or schema
  validation are *quarantined* — written to a CSV with the failure reason —
  while the rest of the batch continues through the pipeline. A `PipelineResult`
  reports exactly how many rows were extracted, loaded, and quarantined.
- **Failures fail loud.** Anything the pipeline can't recover from (missing
  source file, unknown component type, a loader that can't write) raises a
  typed exception (`ExtractionError`, `ConfigError`, `LoadError`, …) instead
  of silently producing partial output.
- **Retry with backoff is explicit, not magic.** `retry.py` is a small,
  dependency-free decorator with exponential backoff + jitter, used by the
  API extractor for transient network failures. It's about 60 lines and
  fully unit-tested rather than pulled in from a third-party package.

## Architecture

```
                 ┌────────────┐     ┌───────────────────┐     ┌───────────┐
YAML config ───▶ │  Extractor │ ──▶ │ Transformer chain  │ ──▶ │  Loader(s) │
                 │ (csv/api)  │     │ clean → coerce →   │     │ (sqlite/   │
                 └────────────┘     │ dedupe → derive →  │     │  parquet)  │
                                     │ validate           │     └───────────┘
                                     └─────────┬──────────┘
                                               │ invalid rows
                                               ▼
                                    quarantine.csv (reason per row)
```

Each stage is a `Protocol` (`Extractor`, `Transformer`, `Loader`), so new
implementations don't need to inherit from anything — they just need the
right method signature — and get picked up by decorating them with
`@extractor_registry.register("name")` (and the transformer/loader
equivalents).

## Project layout

```
src/etl_pipeline/
  extract/       CsvExtractor, ApiExtractor (paginated, retrying)
  transform/     cleaning transformers + Pydantic schema validation
  load/          SqliteLoader, ParquetLoader
  batch.py       Batch / QuarantinedRecord — the data passed between stages
  config.py      YAML -> PipelineConfig (Pydantic)
  registry.py    generic name -> class registry powering the plugin system
  retry.py       exponential backoff decorator
  pipeline.py    Pipeline orchestrator + PipelineResult
  cli.py         Typer CLI (`etl-pipeline run --config ...`)
configs/         declarative pipeline definitions
data/sample/     sample CSV with deliberately messy rows
tests/           pytest suite (unit + end-to-end integration)
```

## Quickstart

```bash
cd senior-python-etl-pipeline
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

etl-pipeline run --config configs/sample_pipeline.yaml
```

This reads `data/sample/sales_sample.csv` (10 rows, several intentionally
broken: a duplicate order, a zero quantity, an unparseable date, a missing
price, an invalid email) and produces:

- `output/sales.db` — SQLite table with the 5 clean, validated rows
- `output/sales.parquet` — the same rows in Parquet
- `output/quarantine.csv` — the 5 rejected rows with a `_quarantine_reason` column

```
'daily_sales_pipeline' complete in 0.031s -- extracted=10 loaded=5 quarantined=5
```

## Writing your own pipeline

Pipelines are YAML — no code required for the common case:

```yaml
name: my_pipeline
extractor:
  type: csv
  params:
    path: data/my_source.csv
transformers:
  - type: trim_whitespace
  - type: type_coercion
    params:
      int_fields: [quantity]
      float_fields: [unit_price]
  - type: validate
quarantine:
  path: output/quarantine.csv
loaders:
  - type: sqlite
    params: { db_path: output/my.db, table: my_table }
```

Run it with `etl-pipeline run --config path/to/that.yaml`.

To add a new source or sink, implement the relevant protocol and register it:

```python
from etl_pipeline.load.base import loader_registry

@loader_registry.register("s3_csv")
class S3CsvLoader:
    def __init__(self, bucket: str, key: str) -> None: ...
    def load(self, records: list[dict]) -> LoadResult: ...
```

You can also sanity-check a config without running it (handy in CI or a
pre-deploy check):

```bash
etl-pipeline validate --config configs/sample_pipeline.yaml
```

## Testing

```bash
pytest                 # unit + integration tests, with coverage report
ruff check .           # lint
mypy src                # type-check
```

The test suite covers each layer in isolation (extractors, each transformer,
each loader, the retry decorator, the registry) plus a full end-to-end
integration test that runs the sample CSV through the real pipeline and
asserts the exact extracted/loaded/quarantined counts.

## Docker

```bash
docker build -t etl-pipeline .
docker run --rm etl-pipeline run --config configs/sample_pipeline.yaml
```

## CI

`.github/workflows/etl-pipeline-ci.yml` runs ruff, mypy, and pytest across
Python 3.10–3.12 on every push/PR touching this project, then builds the
Docker image and smoke-tests it.
