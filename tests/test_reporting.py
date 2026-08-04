from pathlib import Path

from app.providers.mock import MockProvider
from app.providers.mock_embeddings import MockEmbeddingProvider
from app.retrieval.runbook_index import RunbookVectorIndex
from app.services.investigation import InvestigationService
from app.services.reporting import ReportSynthesisService
from app.tools.repository import SyntheticDataRepository
from app.tools.runbooks import RunbookSearchTool


async def test_mock_report_uses_known_evidence_citations(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    repository = SyntheticDataRepository(root / "sample-data")
    index = RunbookVectorIndex(
        repository,
        MockEmbeddingProvider(),
        tmp_path / "index.json",
    )
    investigation = await InvestigationService(
        repository,
        RunbookSearchTool(index),
    ).investigate("database-port-mismatch")

    report, validation = await ReportSynthesisService(MockProvider()).generate(investigation)

    assert "[LOG-001]" in report.content
    assert validation.has_evidence_citations is True
    assert validation.unknown_evidence_ids == []
    assert "GIT-001" in validation.cited_evidence_ids
