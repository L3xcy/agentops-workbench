from collections.abc import Sequence

from app.models import ChatMessage, ChatResponse, ProviderStatus
from app.providers.base import LLMProvider


class MockProvider(LLMProvider):
    """Deterministic local provider for tests, CI, and the initial UI."""

    model = "mock-investigator-v1"

    async def chat(self, messages: Sequence[ChatMessage]) -> ChatResponse:
        latest = next((item.content for item in reversed(messages) if item.role == "user"), "")
        if "EVIDENCE PACKAGE" in latest:
            content = (
                "## Incident Summary\n\n"
                "The deterministic test provider confirms that an evidence package was supplied. "
                "The observed application error is recorded in [LOG-001], the relevant deployment "
                "is recorded in [DEPLOY-001], and its associated change is recorded in "
                "[GIT-001].\n\n"
                "## Recommended Next Steps\n\n"
                "Review the scenario-specific runbook [RUNBOOK-001] and validate the hypothesis in "
                "a controlled environment. The mock provider does not assert a root cause."
            )
        else:
            content = (
                "The local mock provider received the investigation question: "
                f'"{latest}". Use the investigation endpoint to collect evidence and produce a '
                "cited report."
            )
        return ChatResponse(provider="mock", model=self.model, content=content)

    async def health(self) -> ProviderStatus:
        return ProviderStatus(
            provider="mock",
            available=True,
            model=self.model,
            detail="Deterministic provider is ready; no external model is required.",
        )
