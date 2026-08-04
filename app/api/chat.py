from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings
from app.models import ChatMessage, ChatRequest, ChatResponse
from app.providers import create_provider
from app.providers.base import ProviderError

router = APIRouter(prefix="/api", tags=["local-model"])

SYSTEM_MESSAGE = (
    "You are an incident investigation assistant. Separate observed evidence from inference, "
    "do not invent facts, and state when the available evidence is insufficient."
)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ChatResponse:
    message = request.message.strip()
    if len(message) > settings.max_input_characters:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Message exceeds {settings.max_input_characters} characters.",
        )
    try:
        provider = create_provider(settings)
        return await provider.chat(
            [
                ChatMessage(role="system", content=SYSTEM_MESSAGE),
                ChatMessage(role="user", content=message),
            ]
        )
    except (ProviderError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
