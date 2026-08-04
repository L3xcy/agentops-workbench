from pathlib import Path

import httpx

from app.config import Settings
from app.providers.mock_embeddings import MockEmbeddingProvider
from app.providers.ollama_embeddings import OllamaEmbeddingProvider
from app.retrieval.runbook_index import RunbookVectorIndex
from app.tools.repository import SyntheticDataRepository


async def test_mock_embeddings_are_deterministic_and_normalized() -> None:
    provider = MockEmbeddingProvider()
    first, second = await provider.embed(["database connection", "database connection"])
    assert first == second
    assert round(sum(value * value for value in first), 6) == 1.0


async def test_ollama_embedding_response_mapping() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"embeddings": [[0.2, 0.8]]})
    )
    provider = OllamaEmbeddingProvider(Settings(), transport=transport)
    assert await provider.embed(["runbook text"]) == [[0.2, 0.8]]


async def test_runbook_index_uses_cache(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    repository = SyntheticDataRepository(root / "sample-data")
    cache = tmp_path / "index.json"
    provider = MockEmbeddingProvider()
    index = RunbookVectorIndex(repository, provider, cache)

    built = await index.build()
    cached = await RunbookVectorIndex(repository, provider, cache).build()

    assert cache.is_file()
    assert built.fingerprint == cached.fingerprint
    assert built.embedding_model == "mock-hashed-embedding-v1"
    results = await index.search("database connection refused port", limit=2)
    assert results[0].chunk.document == "database-connections.md"
