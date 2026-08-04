from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.models import ModelCatalog
from app.services.model_catalog import ModelCatalogService

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/model-catalog", response_model=ModelCatalog)
async def model_catalog(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ModelCatalog:
    return await ModelCatalogService(settings).catalog()
