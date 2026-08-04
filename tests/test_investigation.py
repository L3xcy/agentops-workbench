from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.providers.mock_embeddings import MockEmbeddingProvider
from app.retrieval.runbook_index import RunbookVectorIndex
from app.services.investigation import InvestigationService
from app.tools.repository import DataAccessError, SyntheticDataRepository
from app.tools.runbooks import RunbookSearchTool

ROOT = Path(__file__).resolve().parents[1]
repository = SyntheticDataRepository(ROOT / "sample-data")
client = TestClient(app)


def investigation_service(cache_path: Path) -> InvestigationService:
    index = RunbookVectorIndex(repository, MockEmbeddingProvider(), cache_path)
    return InvestigationService(repository, RunbookSearchTool(index))


@pytest.mark.parametrize(
    ("scenario_id", "expected_fragment"),
    [
        ("database-port-mismatch", "connection refused"),
        ("upstream-timeout", "Upstream timeout"),
        ("connection-pool-exhaustion", "pool exhausted"),
    ],
)
async def test_each_scenario_collects_four_evidence_types(
    scenario_id: str, expected_fragment: str, tmp_path: Path
) -> None:
    result = await investigation_service(tmp_path / "index.json").investigate(scenario_id)
    assert {item.kind for item in result.evidence} == {
        "log",
        "deployment",
        "git_change",
        "runbook",
    }
    assert len(result.trace) == 4
    assert any(expected_fragment.casefold() in item.summary.casefold() for item in result.evidence)


async def test_unknown_scenario_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(DataAccessError):
        await investigation_service(tmp_path / "index.json").investigate("../../private")


def test_scenarios_endpoint() -> None:
    response = client.get("/api/scenarios")
    assert response.status_code == 200
    assert len(response.json()) == 3


def test_investigation_endpoint_exposes_trace_and_evidence() -> None:
    response = client.post(
        "/api/investigations",
        json={"scenario_id": "database-port-mismatch"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert len(body["trace"]) == 4
    assert len(body["evidence"]) >= 6
    assert body["report"]["provider"] == "mock"
    assert body["report_validation"]["has_evidence_citations"] is True
    assert body["report_validation"]["unknown_evidence_ids"] == []
    assert body["evaluation"]["score"] >= 0
    assert len(body["evaluation"]["metrics"]) == 4


def test_investigation_rejects_a_model_outside_the_catalog() -> None:
    response = client.post(
        "/api/investigations",
        json={
            "scenario_id": "database-port-mismatch",
            "provider": "mock",
            "model": "invented-model",
        },
    )
    assert response.status_code == 422
    assert "not available" in response.json()["detail"]
