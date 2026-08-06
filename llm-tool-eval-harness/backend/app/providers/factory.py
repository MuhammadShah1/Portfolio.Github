from app.config import get_settings
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.base import ModelProvider
from app.providers.mock_provider import MockProvider


def get_provider(requested: str = "auto") -> ModelProvider:
    """Resolve a provider name to an instance.

    "auto" prefers Anthropic when ANTHROPIC_API_KEY is configured and falls
    back to the mock provider otherwise, so the same code path works in a
    laptop demo and in a deployment with real credentials.
    """
    settings = get_settings()

    if requested == "mock":
        return MockProvider()

    if requested == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not configured")
        return AnthropicProvider(api_key=settings.anthropic_api_key, model=settings.anthropic_model)

    if requested == "auto":
        if settings.anthropic_api_key:
            return AnthropicProvider(api_key=settings.anthropic_api_key, model=settings.anthropic_model)
        return MockProvider()

    raise ValueError(f"unknown provider '{requested}'")
