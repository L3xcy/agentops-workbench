from abc import ABC, abstractmethod
from collections.abc import Sequence

from app.models import ChatMessage, ChatResponse, ProviderStatus


class ProviderError(RuntimeError):
    """Raised when an LLM provider cannot complete a request safely."""


class LLMProvider(ABC):
    @abstractmethod
    async def chat(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        """Generate one non-streaming chat response."""

    @abstractmethod
    async def health(self) -> ProviderStatus:
        """Return provider connectivity and model availability."""


class EmbeddingProvider(ABC):
    @property
    @abstractmethod
    def model(self) -> str:
        """Return the stable embedding model identifier."""

    @abstractmethod
    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one normalized vector for each input text."""
