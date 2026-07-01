"""LLM provider factory (Ollama only)."""

from functools import lru_cache

from app.core.config import Settings
from app.services.llm.base import LLMProvider
from app.services.llm.model_resolver import OllamaModelResolver
from app.services.llm.ollama import OllamaProvider


@lru_cache
def get_model_resolver() -> OllamaModelResolver:
    from app.core.config import get_settings

    return OllamaModelResolver(get_settings())


def create_llm_provider(settings: Settings) -> LLMProvider:
    """Return the Ollama LLM provider."""
    return OllamaProvider(settings, resolver=get_model_resolver())


@lru_cache
def get_llm_provider() -> LLMProvider:
    """Cached LLM provider singleton."""
    from app.core.config import get_settings

    return create_llm_provider(get_settings())
