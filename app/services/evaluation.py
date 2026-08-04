from pydantic import BaseModel

from app.models import EvaluationMetric, EvaluationResult, InvestigationResult
from app.tools.repository import DataAccessError, SyntheticDataRepository


class EvaluationExpectation(BaseModel):
    scenario_id: str
    root_cause_term_groups: list[list[str]]
    required_evidence_ids: list[str]
    forbidden_claims: list[str]


class EvaluationService:
    """Deterministic, explainable checks for one synthetic benchmark case."""

    def __init__(self, repository: SyntheticDataRepository):
        self.repository = repository

    def expectation(self, scenario_id: str) -> EvaluationExpectation:
        for item in self.repository.read_json("evaluations.json"):
            expectation = EvaluationExpectation.model_validate(item)
            if expectation.scenario_id == scenario_id:
                return expectation
        raise DataAccessError(f"No evaluation expectation for scenario: {scenario_id}")

    def evaluate(self, investigation: InvestigationResult) -> EvaluationResult:
        if not investigation.report or not investigation.report_validation:
            raise ValueError("A generated and validated report is required for evaluation.")
        expected = self.expectation(investigation.scenario.id)
        content = investigation.report.content.casefold()
        cited = set(investigation.report_validation.cited_evidence_ids)

        missing_groups = [
            group
            for group in expected.root_cause_term_groups
            if not any(term.casefold() in content for term in group)
        ]
        root_score = 1 - len(missing_groups) / max(1, len(expected.root_cause_term_groups))

        required = set(expected.required_evidence_ids)
        missing_evidence = sorted(required - cited)
        coverage_score = len(required & cited) / max(1, len(required))

        validation = investigation.report_validation
        citation_score = (
            1.0
            if validation.has_evidence_citations and not validation.unknown_evidence_ids
            else 0.0
        )

        unsupported = [
            phrase for phrase in expected.forbidden_claims if phrase.casefold() in content
        ]
        grounding_score = 1.0 if not unsupported else 0.0

        metrics = [
            EvaluationMetric(
                name="root_cause_terms",
                score=root_score,
                weight=0.30,
                detail=(
                    "Expected root-cause concepts are present."
                    if not missing_groups
                    else f"Missing {len(missing_groups)} expected concept group(s)."
                ),
            ),
            EvaluationMetric(
                name="critical_evidence_coverage",
                score=coverage_score,
                weight=0.30,
                detail=(
                    "All critical evidence is cited."
                    if not missing_evidence
                    else f"Missing citations: {', '.join(missing_evidence)}"
                ),
            ),
            EvaluationMetric(
                name="citation_validity",
                score=citation_score,
                weight=0.25,
                detail=(
                    "All cited evidence IDs exist."
                    if citation_score
                    else "The report has missing or unknown evidence citations."
                ),
            ),
            EvaluationMetric(
                name="forbidden_claim_check",
                score=grounding_score,
                weight=0.15,
                detail=(
                    "No known unsupported claim pattern was found."
                    if not unsupported
                    else f"Unsupported patterns: {', '.join(unsupported)}"
                ),
            ),
        ]
        score = round(sum(metric.score * metric.weight for metric in metrics) * 100, 1)
        grade = (
            "excellent"
            if score >= 90
            else "good"
            if score >= 75
            else "needs_review"
            if score >= 50
            else "failed"
        )
        return EvaluationResult(
            score=score,
            grade=grade,
            metrics=metrics,
            missing_root_cause_groups=missing_groups,
            missing_evidence_ids=missing_evidence,
            unsupported_claim_matches=unsupported,
        )
