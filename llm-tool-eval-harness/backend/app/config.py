from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, overridable via environment variables / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "LLM Tool-Use Eval Harness"
    database_url: str = "sqlite:///./eval_harness.db"

    # If unset, the app falls back to MockProvider so the whole stack runs
    # end-to-end with no external API access or secrets required.
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5"

    # Safety limit on the agentic tool-use loop per eval case / chat turn.
    max_tool_iterations: int = 4

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
