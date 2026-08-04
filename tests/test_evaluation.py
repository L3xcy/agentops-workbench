from pathlib import Path

from app.models import ChatResponse, ReportValidation
from app.providers.mock_embeddings import MockEmbeddingProvider
from app.retrieval.runbook_index import RunbookVectorIndex
from app.services.evaluation import EvaluationService
from app.services.investigation import InvestigationService
from app.tools.repository import SyntheticDataRepository
from app.tools.runbooks import RunbookSearchTool


async def investigation(tmp_path: Path):
    root = Path(__file__).resolve().parents[1]
    repository = SyntheticDataRepository(root / "sample-data")
    index = RunbookVectorIndex(repository, MockEmbeddingProvider(), tmp_path / "index.json")
    result = await InvestigationService(repository, RunbookSearchTool(index)).investigate(
        "database-port-mismatch"
    )
    return repository, result


async def test_grounded_report_receives_excellent_score(tmp_path: Path) -> None:
    repository, result = await investigation(tmp_path)
    result.report = ChatResponse(
        provider="mock",
        model="evaluation-fixture",
        content=(
            "A configuration mismatch left the application using 5432 after the listener moved "
            "to 6432 [LOG-001] [LOG-002] [DEPLOY-001] [GIT-001]."
        ),
    )
    result.report_validation = ReportValidation(
        cited_evidence_ids=["LOG-001", "LOG-002", "DEPLOY-001", "GIT-001"],
        unknown_evidence_ids=[],
        has_evidence_citations=True,
    )

    evaluation = EvaluationService(repository).evaluate(result)

    assert evaluation.score == 100
    assert evaluation.grade == "excellent"


async def test_forbidden_claim_is_reported(tmp_path: Path) -> None:
    repository, result = await investigation(tmp_path)
    result.report = ChatResponse(
        provider="mock",
        model="evaluation-fixture",
        content="The firewall blocked the connection.",
    )
    result.report_validation = ReportValidation(
        cited_evidence_ids=[], unknown_evidence_ids=[], has_evidence_citations=False
    )

    evaluation = EvaluationService(repository).evaluate(result)

    assert "firewall blocked the connection" in evaluation.unsupported_claim_matches
    assert evaluation.grade == "failed"
