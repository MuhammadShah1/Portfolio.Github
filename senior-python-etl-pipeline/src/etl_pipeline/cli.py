"""Command-line entry point: ``etl-pipeline run --config configs/pipeline.yaml``."""

from __future__ import annotations

import typer

from etl_pipeline.config import load_pipeline_config
from etl_pipeline.exceptions import ConfigError, PipelineError
from etl_pipeline.logging_config import configure_logging
from etl_pipeline.pipeline import Pipeline

app = typer.Typer(add_completion=False, help="Run config-driven ETL pipelines.")


@app.command()
def run(
    config: str = typer.Option(..., "--config", "-c", help="Path to a pipeline YAML file."),
    log_level: str = typer.Option("INFO", "--log-level", help="Logging level."),
    json_logs: bool = typer.Option(False, "--json-logs", help="Emit structured JSON logs."),
) -> None:
    """Run the pipeline described by CONFIG and print a summary."""
    configure_logging(level=log_level, json_format=json_logs)

    try:
        pipeline = Pipeline.from_config_file(config)
        result = pipeline.run()
    except PipelineError as exc:
        typer.secho(f"Pipeline failed: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(
        f"'{result.name}' complete in {result.duration_seconds}s -- "
        f"extracted={result.rows_extracted} loaded={result.rows_loaded} "
        f"quarantined={result.rows_quarantined}"
    )
    if not result.success:
        raise typer.Exit(code=1)


@app.command()
def validate(
    config: str = typer.Option(..., "--config", "-c", help="Path to a pipeline YAML file."),
) -> None:
    """Validate CONFIG without extracting, transforming, or loading any data."""
    try:
        parsed = load_pipeline_config(config)
    except ConfigError as exc:
        typer.secho(f"Invalid config: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(
        f"'{parsed.name}' is valid: {len(parsed.transformers)} transformer(s), "
        f"{len(parsed.loaders)} loader(s)"
    )


def main() -> None:
    app()


if __name__ == "__main__":
    main()
