from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings
from app.models import InvestigationRequest, InvestigationResult, Scenario
from app.providers import create_embedding_provider, create_provider
from app.providers.base import ProviderError
from app.retrieval.runbook_index import RunbookVectorIndex
from app.services.evaluation import EvaluationService
from app.services.investigation import InvestigationService
from app.services.model_catalog import ModelCatalogService, ModelSelectionError
from app.services.reporting import ReportSynthesisService
from app.tools.repository import DataAccessError, SyntheticDataRepository
from app.tools.runbooks import RunbookSearchTool

router = APIRouter(prefix="/api", tags=["investigations"])


def service(settings: Settings) -> InvestigationService:
    repository = SyntheticDataRepository(settings.project_root / "sample-data")
    index = RunbookVectorIndex(
        repository=repository,
        provider=create_embedding_provider(settings),
        cache_path=settings.project_root / "runtime-data" / "runbook-index.json",
    )
    return InvestigationService(repository, RunbookSearchTool(index))


@router.get("/scenarios", response_model=list[Scenario])
async def scenarios(
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[Scenario]:
    return service(settings).repository.scenarios()


@router.post("/investigations", response_model=InvestigationResult)
async def investigate(
    request: InvestigationRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> InvestigationResult:
    selected_provider: str | None = None
    selected_model: str | None = None
    if request.generate_report:
        try:
            selected_provider, selected_model = await ModelCatalogService(settings).resolve(
                request.provider, request.model
            )
        except (ModelSelectionError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
            ) from exc
    try:
        investigation_service = service(settings)
        result = await investigation_service.investigate(request.scenario_id, request.question)
    except DataAccessError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if not request.generate_report:
        return result
    try:
        reporting = ReportSynthesisService(
            create_provider(settings, provider_name=selected_provider, model=selected_model)
        )
        report, validation = await reporting.generate(result)
        result.report = report
        result.report_validation = validation
        result.status = "completed"
        result.evaluation = EvaluationService(investigation_service.repository).evaluate(result)
    except ProviderError as exc:
        result.report_error = str(exc)
    return result
