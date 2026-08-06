from app.config import get_settings
from app.providers.base import ModelProvider
from app.providers.mock_provider import MockProvider
from app.providers.remote_provider import RemoteProvider


def get_provider(requested: str = "auto") -> ModelProvider:
    """Resolve a provider name to an instance.

    "auto" prefers the remote provider when LLM_API_KEY is configured and
    falls back to the mock provider otherwise, so the same code path works
    in a laptop demo and in a deployment with real credentials.
    """
    settings = get_settings()

    if requested == "mock":
        return MockProvider()

    if requested == "remote":
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is not configured")
        return RemoteProvider(api_key=settings.llm_api_key, model=settings.llm_model)

    if requested == "auto":
        if settings.llm_api_key:
            return RemoteProvider(api_key=settings.llm_api_key, model=settings.llm_model)
        return MockProvider()

    raise ValueError(f"unknown provider '{requested}'")
