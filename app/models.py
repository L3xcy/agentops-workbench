from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=20000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    provider: str
    model: str
    content: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class ProviderStatus(BaseModel):
    provider: str
    available: bool
    model: str
    detail: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    provider: ProviderStatus | None = None


class Scenario(BaseModel):
    id: str
    title: str
    summary: str
    service: str
    start_time: datetime
    end_time: datetime
    default_question: str
    log_keywords: list[str]
    runbook_query: str


class Evidence(BaseModel):
    id: str
    kind: Literal["log", "deployment", "git_change", "runbook"]
    title: str
    summary: str
    source: str
    observed_at: datetime | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class TraceStep(BaseModel):
    sequence: int
    tool: str
    status: Literal["completed", "failed", "skipped"]
    input_summary: str
    evidence_ids: list[str] = Field(default_factory=list)
    detail: str


class InvestigationRequest(BaseModel):
    scenario_id: str = Field(min_length=1, max_length=100)
    question: str | None = Field(default=None, max_length=4000)
    generate_report: bool = True
    provider: Literal["mock", "ollama", "openai_compatible"] | None = None
    model: str | None = Field(default=None, min_length=1, max_length=150, pattern=r"^[\w./:@+-]+$")


class ModelOption(BaseModel):
    id: str
    label: str
    size_bytes: int | None = None
    local: bool


class ProviderOption(BaseModel):
    id: Literal["mock", "ollama", "openai_compatible"]
    label: str
    kind: Literal["test", "local", "api"]
    available: bool
    detail: str
    models: list[ModelOption] = Field(default_factory=list)


class ModelCatalog(BaseModel):
    default_provider: str
    default_model: str
    embedding_provider: str
    embedding_model: str
    providers: list[ProviderOption]


class ReportValidation(BaseModel):
    cited_evidence_ids: list[str] = Field(default_factory=list)
    unknown_evidence_ids: list[str] = Field(default_factory=list)
    has_evidence_citations: bool


class EvaluationMetric(BaseModel):
    name: str
    score: float = Field(ge=0, le=1)
    weight: float = Field(ge=0, le=1)
    detail: str


class EvaluationResult(BaseModel):
    score: float = Field(ge=0, le=100)
    grade: Literal["excellent", "good", "needs_review", "failed"]
    metrics: list[EvaluationMetric]
    missing_root_cause_groups: list[list[str]] = Field(default_factory=list)
    missing_evidence_ids: list[str] = Field(default_factory=list)
    unsupported_claim_matches: list[str] = Field(default_factory=list)


class InvestigationResult(BaseModel):
    investigation_id: str
    scenario: Scenario
    question: str
    status: Literal["evidence_collected", "completed"]
    evidence: list[Evidence]
    trace: list[TraceStep]
    provisional_summary: str
    report: ChatResponse | None = None
    report_validation: ReportValidation | None = None
    report_error: str | None = None
    evaluation: EvaluationResult | None = None
