from collections.abc import Sequence

import httpx

from app.config import Settings
from app.models import ChatMessage, ChatResponse, ModelOption, ProviderStatus
from app.providers.base import LLMProvider, ProviderError


class OllamaProvider(LLMProvider):
    """Small, explicit client for Ollama's local HTTP API."""

    def __init__(
        self,
        settings: Settings,
        model: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.settings = settings
        self.model = model or settings.ollama_chat_model
        self.base_url = str(settings.ollama_base_url).rstrip("/")
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.settings.request_timeout_seconds,
            transport=self.transport,
        )

    async def chat(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        payload = {
            "model": self.model,
            "messages": [message.model_dump() for message in messages],
            "stream": False,
            "think": False,
        }
        try:
            async with self._client() as client:
                response = await client.post("/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise ProviderError(f"Ollama chat request failed: {exc}") from exc

        content = data.get("message", {}).get("content", "").strip()
        if not content:
            raise ProviderError("Ollama returned an empty chat response.")
        return ChatResponse(
            provider="ollama",
            model=data.get("model", self.model),
            content=content,
            prompt_tokens=data.get("prompt_eval_count"),
            completion_tokens=data.get("eval_count"),
        )

    async def health(self) -> ProviderStatus:
        try:
            async with self._client() as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
                models = {item.get("name", "") for item in response.json().get("models", [])}
        except (httpx.HTTPError, ValueError) as exc:
            return ProviderStatus(
                provider="ollama",
                available=False,
                model=self.settings.ollama_chat_model,
                detail=f"Ollama is unreachable: {exc}",
            )

        requested = self.model
        available = requested in models or any(name.startswith(f"{requested}:") for name in models)
        detail = (
            "Ollama is running and the configured model is installed."
            if available
            else f"Ollama is running, but model '{requested}' is not installed."
        )
        return ProviderStatus(
            provider="ollama", available=available, model=requested, detail=detail
        )

    async def list_models(self) -> list[ModelOption]:
        try:
            async with self._client() as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
                records = response.json().get("models", [])
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise ProviderError(f"Unable to list Ollama models: {exc}") from exc
        return sorted(
            [
                ModelOption(
                    id=record["name"],
                    label=record["name"],
                    size_bytes=record.get("size"),
                    local=True,
                )
                for record in records
                if record.get("name")
                and record.get("name") != self.settings.ollama_embedding_model
            ],
            key=lambda item: item.label.casefold(),
        )
