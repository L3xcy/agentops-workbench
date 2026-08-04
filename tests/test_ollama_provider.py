import httpx

from app.config import Settings
from app.models import ChatMessage
from app.providers.ollama import OllamaProvider


async def test_ollama_chat_response_mapping() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/chat"
        return httpx.Response(
            200,
            json={
                "model": "test-model",
                "message": {"role": "assistant", "content": "Evidence is insufficient."},
                "prompt_eval_count": 12,
                "eval_count": 4,
            },
        )

    provider = OllamaProvider(Settings(), transport=httpx.MockTransport(handler))
    result = await provider.chat([ChatMessage(role="user", content="Investigate")])
    assert result.provider == "ollama"
    assert result.content == "Evidence is insufficient."
    assert result.prompt_tokens == 12


async def test_ollama_health_reports_missing_model() -> None:
    transport = httpx.MockTransport(
        lambda _: httpx.Response(200, json={"models": [{"name": "another-model:latest"}]})
    )
    provider = OllamaProvider(Settings(), transport=transport)
    result = await provider.health()
    assert result.available is False
    assert "not installed" in result.detail
