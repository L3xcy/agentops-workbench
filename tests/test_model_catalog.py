import pytest

from app.config import Settings
from app.providers.mock import MockProvider
from app.services.model_catalog import ModelCatalogService, ModelSelectionError


async def test_mock_provider_can_be_selected_without_network_access() -> None:
    service = ModelCatalogService(Settings(provider="mock", embedding_provider="mock"))
    provider, model = await service.resolve("mock", MockProvider.model)
    assert provider == "mock"
    assert model == MockProvider.model


async def test_unknown_mock_model_is_rejected() -> None:
    service = ModelCatalogService(Settings(provider="mock", embedding_provider="mock"))
    with pytest.raises(ModelSelectionError, match="not available"):
        await service.resolve("mock", "invented-model")
