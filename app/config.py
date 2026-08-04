from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="AGENTOPS_",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "test", "production"] = "development"
    provider: Literal["mock", "ollama", "openai_compatible"] = "mock"
    embedding_provider: Literal["mock", "ollama"] = "mock"
    ollama_base_url: HttpUrl = "http://127.0.0.1:11434"
    ollama_chat_model: str = Field(default="qwen3.5:9b", min_length=1, max_length=100)
    ollama_embedding_model: str = Field(
        default="nomic-embed-text:latest", min_length=1, max_length=100
    )
    request_timeout_seconds: float = Field(default=60, ge=1, le=300)
    max_input_characters: int = Field(default=4000, ge=100, le=20000)
    api_enabled: bool = False
    api_label: str = Field(default="OpenAI-compatible API", min_length=1, max_length=60)
    api_base_url: HttpUrl = "http://127.0.0.1:1234/v1"
    api_key: SecretStr | None = None
    api_models: str = Field(default="", max_length=2000)
    project_root: Path = Path(__file__).resolve().parents[1]

    @property
    def configured_api_models(self) -> list[str]:
        return [item.strip() for item in self.api_models.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
