from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, overridable via environment variables / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "LLM Tool-Use Eval Harness"
    database_url: str = "sqlite:///./eval_harness.db"

    # If unset, the app falls back to MockProvider so the whole stack runs
    # end-to-end with no external API access or secrets required. When set,
    # llm_model must be a model identifier valid for whichever provider
    # llm_api_key belongs to.
    llm_api_key: str | None = None
    llm_model: str = ""

    # Safety limit on the agentic tool-use loop per eval case / chat turn.
    max_tool_iterations: int = 4

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
