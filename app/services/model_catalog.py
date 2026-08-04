from app.config import Settings
from app.models import ModelCatalog, ModelOption, ProviderOption
from app.providers import MockProvider, OllamaProvider, OpenAICompatibleProvider, default_model
from app.providers.base import ProviderError


class ModelSelectionError(ValueError):
    """Raised when a browser requests a provider or model not exposed by the server."""


class ModelCatalogService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def catalog(self) -> ModelCatalog:
        providers = [self._mock_option(), await self._ollama_option()]
        if self.settings.api_enabled:
            providers.append(await self._api_option())

        selected_provider = self.settings.provider
        try:
            selected_model = default_model(self.settings, selected_provider)
        except ValueError:
            selected_provider = "mock"
            selected_model = MockProvider.model

        return ModelCatalog(
            default_provider=selected_provider,
            default_model=selected_model,
            embedding_provider=self.settings.embedding_provider,
            embedding_model=self.settings.ollama_embedding_model,
            providers=providers,
        )

    async def resolve(self, provider_name: str | None, model: str | None) -> tuple[str, str]:
        selected_provider = provider_name or self.settings.provider
        selected_model = model or default_model(self.settings, selected_provider)
        option = await self._provider_option(selected_provider)
        if not option.available:
            raise ModelSelectionError(option.detail)
        allowed_models = {item.id for item in option.models}
        if selected_model not in allowed_models:
            raise ModelSelectionError(
                f"Model '{selected_model}' is not available from provider '{selected_provider}'."
            )
        return selected_provider, selected_model

    async def _provider_option(self, provider_name: str) -> ProviderOption:
        if provider_name == "mock":
            return self._mock_option()
        if provider_name == "ollama":
            return await self._ollama_option()
        if provider_name == "openai_compatible" and self.settings.api_enabled:
            return await self._api_option()
        raise ModelSelectionError(f"Provider '{provider_name}' is not enabled by the server.")

    @staticmethod
    def _mock_option() -> ProviderOption:
        return ProviderOption(
            id="mock",
            label="Deterministic mock",
            kind="test",
            available=True,
            detail="No model runtime or API is required.",
            models=[
                ModelOption(id=MockProvider.model, label=MockProvider.model, local=True)
            ],
        )

    async def _ollama_option(self) -> ProviderOption:
        provider = OllamaProvider(self.settings)
        try:
            models = await provider.list_models()
        except ProviderError as exc:
            return ProviderOption(
                id="ollama",
                label="Ollama (local)",
                kind="local",
                available=False,
                detail=str(exc),
            )
        return ProviderOption(
            id="ollama",
            label="Ollama (local)",
            kind="local",
            available=bool(models),
            detail=(
                f"Discovered {len(models)} installed local model(s)."
                if models
                else "Ollama is running, but no local models are installed."
            ),
            models=models,
        )

    async def _api_option(self) -> ProviderOption:
        configured = self.settings.configured_api_models
        probe_model = configured[0] if configured else "catalog-probe"
        provider = OpenAICompatibleProvider(self.settings, model=probe_model)
        try:
            models = await provider.list_models()
        except ProviderError as exc:
            return ProviderOption(
                id="openai_compatible",
                label=self.settings.api_label,
                kind="api",
                available=False,
                detail=str(exc),
            )
        return ProviderOption(
            id="openai_compatible",
            label=self.settings.api_label,
            kind="api",
            available=bool(models),
            detail=(
                f"Discovered {len(models)} server-approved API model(s)."
                if models
                else "The API is reachable, but it exposed no approved models."
            ),
            models=models,
        )
