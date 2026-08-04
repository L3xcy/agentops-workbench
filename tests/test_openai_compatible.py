import json

import httpx
from pydantic import SecretStr

from app.config import Settings
from app.models import ChatMessage
from app.providers.openai_compatible import OpenAICompatibleProvider


def api_settings() -> Settings:
    return Settings(
        api_enabled=True,
        api_base_url="https://models.example.test/v1",
        api_key=SecretStr("server-only-secret"),
        api_models="approved-model,second-model",
        _env_file=None,
    )


async def test_openai_compatible_chat_mapping_and_server_side_auth() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer server-only-secret"
        payload = json.loads(request.content)
        assert payload["model"] == "approved-model"
        return httpx.Response(
            200,
            json={
                "model": "approved-model",
                "choices": [{"message": {"content": "Cited report [LOG-001]."}}],
                "usage": {"prompt_tokens": 21, "completion_tokens": 7},
            },
        )

    provider = OpenAICompatibleProvider(
        api_settings(), "approved-model", transport=httpx.MockTransport(handler)
    )
    result = await provider.chat([ChatMessage(role="user", content="Investigate")])
    assert result.provider == "openai_compatible"
    assert result.content == "Cited report [LOG-001]."
    assert result.prompt_tokens == 21


async def test_api_model_discovery_applies_server_allowlist() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        return httpx.Response(
            200,
            json={"data": [{"id": "unapproved-model"}, {"id": "approved-model"}]},
        )

    provider = OpenAICompatibleProvider(
        api_settings(), "approved-model", transport=httpx.MockTransport(handler)
    )
    models = await provider.list_models()
    assert [item.id for item in models] == ["approved-model"]
    assert all(item.local is False for item in models)
