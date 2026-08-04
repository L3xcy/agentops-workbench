from collections.abc import Sequence

import httpx

from app.config import Settings
from app.models import ChatMessage, ChatResponse, ModelOption, ProviderStatus
from app.providers.base import LLMProvider, ProviderError


class OpenAICompatibleProvider(LLMProvider):
    """Server-side client for explicitly configured OpenAI-compatible chat APIs."""

    def __init__(
        self,
        settings: Settings,
        model: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.settings = settings
        self.model = model
        self.base_url = f"{str(settings.api_base_url).rstrip('/')}/"
        self.transport = transport

    def _headers(self) -> dict[str, str]:
        if not self.settings.api_key:
            return {}
        return {"Authorization": f"Bearer {self.settings.api_key.get_secret_value()}"}

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            headers=self._headers(),
            timeout=self.settings.request_timeout_seconds,
            transport=self.transport,
        )

    async def chat(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        payload = {
            "model": self.model,
            "messages": [message.model_dump() for message in messages],
            "stream": False,
            "temperature": 0.1,
        }
        try:
            async with self._client() as client:
                response = await client.post("chat/completions", json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"API chat request failed: {exc}") from exc
        if not content:
            raise ProviderError("The configured API returned an empty chat response.")
        usage = data.get("usage", {})
        return ChatResponse(
            provider="openai_compatible",
            model=data.get("model", self.model),
            content=content,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )

    async def list_models(self) -> list[ModelOption]:
        try:
            async with self._client() as client:
                response = await client.get("models")
                response.raise_for_status()
                records = response.json().get("data", [])
        except httpx.HTTPStatusError as exc:
            if (
                exc.response.status_code in {404, 405}
                and self.settings.configured_api_models
            ):
                return self._configured_models()
            raise ProviderError(f"Unable to list API models: {exc}") from exc
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise ProviderError(f"Unable to list API models: {exc}") from exc
        discovered = [
            item.get("id") for item in records if isinstance(item, dict) and item.get("id")
        ]
        allowed = set(self.settings.configured_api_models)
        if allowed:
            discovered = [model for model in discovered if model in allowed]
        return [ModelOption(id=model, label=model, local=False) for model in sorted(discovered)]

    def _configured_models(self) -> list[ModelOption]:
        return [
            ModelOption(id=model, label=model, local=False)
            for model in self.settings.configured_api_models
        ]

    async def health(self) -> ProviderStatus:
        if not self.settings.api_enabled:
            return ProviderStatus(
                provider="openai_compatible",
                available=False,
                model=self.model,
                detail="OpenAI-compatible API access is disabled.",
            )
        try:
            models = await self.list_models()
        except ProviderError as exc:
            return ProviderStatus(
                provider="openai_compatible",
                available=False,
                model=self.model,
                detail=str(exc),
            )
        available = any(item.id == self.model for item in models)
        return ProviderStatus(
            provider="openai_compatible",
            available=available,
            model=self.model,
            detail=(
                "The configured API and model are available."
                if available
                else f"Model '{self.model}' is not in the allowed API model list."
            ),
        )
