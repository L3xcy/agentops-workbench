from app.config import Settings
from app.providers.base import EmbeddingProvider, LLMProvider
from app.providers.mock import MockProvider
from app.providers.mock_embeddings import MockEmbeddingProvider
from app.providers.ollama import OllamaProvider
from app.providers.ollama_embeddings import OllamaEmbeddingProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


def default_model(settings: Settings, provider_name: str | None = None) -> str:
    selected = provider_name or settings.provider
    if selected == "ollama":
        return settings.ollama_chat_model
    if selected == "openai_compatible":
        models = settings.configured_api_models
        if not models:
            raise ValueError("Configure at least one AGENTOPS_API_MODELS entry.")
        return models[0]
    return MockProvider.model


def create_provider(
    settings: Settings,
    provider_name: str | None = None,
    model: str | None = None,
) -> LLMProvider:
    selected = provider_name or settings.provider
    if selected == "ollama":
        return OllamaProvider(settings, model=model)
    if selected == "openai_compatible":
        return OpenAICompatibleProvider(settings, model=model or default_model(settings, selected))
    return MockProvider()


def create_embedding_provider(settings: Settings) -> EmbeddingProvider:
    if settings.embedding_provider == "ollama":
        return OllamaEmbeddingProvider(settings)
    return MockEmbeddingProvider()


__all__ = [
    "EmbeddingProvider",
    "LLMProvider",
    "MockEmbeddingProvider",
    "MockProvider",
    "OllamaEmbeddingProvider",
    "OllamaProvider",
    "OpenAICompatibleProvider",
    "create_embedding_provider",
    "create_provider",
    "default_model",
]
