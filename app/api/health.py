from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.config import Settings, get_settings
from app.models import HealthResponse, ProviderStatus
from app.providers import create_provider

router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=HealthResponse)
async def readiness(
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    try:
        provider_status = await create_provider(settings).health()
    except ValueError as exc:
        provider_status = ProviderStatus(
            provider=settings.provider,
            available=False,
            model="not configured",
            detail=str(exc),
        )
    if not provider_status.available:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="degraded", provider=provider_status)
    return HealthResponse(status="ok", provider=provider_status)
