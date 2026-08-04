from collections.abc import Sequence

import httpx

from app.config import Settings
from app.providers.base import EmbeddingProvider, ProviderError


class OllamaEmbeddingProvider(EmbeddingProvider):
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.settings = settings
        self.base_url = str(settings.ollama_base_url).rstrip("/")
        self.transport = transport

    @property
    def model(self) -> str:
        return self.settings.ollama_embedding_model

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.settings.request_timeout_seconds,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    "/api/embed",
                    json={"model": self.model, "input": list(texts), "truncate": True},
                )
                response.raise_for_status()
                embeddings = response.json()["embeddings"]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise ProviderError(f"Ollama embedding request failed: {exc}") from exc
        if len(embeddings) != len(texts) or any(not vector for vector in embeddings):
            raise ProviderError("Ollama returned an invalid number of embedding vectors.")
        return embeddings
