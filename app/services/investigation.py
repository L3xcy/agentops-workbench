from uuid import uuid4

from app.models import Evidence, InvestigationResult, TraceStep
from app.tools.deployments import DeploymentSearchTool
from app.tools.git_changes import GitChangeTool
from app.tools.logs import LogSearchTool
from app.tools.repository import SyntheticDataRepository
from app.tools.runbooks import RunbookSearchTool


class InvestigationService:
    """Runs a bounded, deterministic evidence-collection plan."""

    def __init__(
        self,
        repository: SyntheticDataRepository,
        runbooks: RunbookSearchTool,
    ):
        self.repository = repository
        self.logs = LogSearchTool(repository)
        self.deployments = DeploymentSearchTool(repository)
        self.git_changes = GitChangeTool(repository)
        self.runbooks = runbooks

    async def investigate(
        self, scenario_id: str, question: str | None = None
    ) -> InvestigationResult:
        scenario = self.repository.scenario(scenario_id)
        resolved_question = (question or scenario.default_question).strip()
        evidence: list[Evidence] = []
        trace: list[TraceStep] = []

        log_evidence = self.logs.run(scenario)
        evidence.extend(log_evidence)
        trace.append(
            self._trace(1, self.logs.name, f"service={scenario.service}", log_evidence)
        )

        deployment_evidence = self.deployments.run(scenario)
        evidence.extend(deployment_evidence)
        trace.append(
            self._trace(
                2,
                self.deployments.name,
                f"service={scenario.service}; lookback=2d",
                deployment_evidence,
            )
        )

        commits = {
            item.data["commit"] for item in deployment_evidence if item.data.get("commit")
        }
        git_evidence = self.git_changes.run(scenario, commits)
        evidence.extend(git_evidence)
        trace.append(
            self._trace(3, self.git_changes.name, f"commits={sorted(commits)}", git_evidence)
        )

        runbook_evidence = await self.runbooks.run(scenario.runbook_query)
        evidence.extend(runbook_evidence)
        trace.append(
            self._trace(
                4,
                self.runbooks.name,
                f"query={scenario.runbook_query}",
                runbook_evidence,
            )
        )

        kinds = sorted({item.kind for item in evidence})
        summary = (
            f"Collected {len(evidence)} evidence items across {', '.join(kinds)}. "
            "No root-cause conclusion has been generated yet; the next phase will ask the "
            "local Ollama model to synthesize only this evidence."
        )
        return InvestigationResult(
            investigation_id=str(uuid4()),
            scenario=scenario,
            question=resolved_question,
            status="evidence_collected",
            evidence=evidence,
            trace=trace,
            provisional_summary=summary,
        )

    @staticmethod
    def _trace(
        sequence: int, tool: str, input_summary: str, evidence: list[Evidence]
    ) -> TraceStep:
        return TraceStep(
            sequence=sequence,
            tool=tool,
            status="completed",
            input_summary=input_summary,
            evidence_ids=[item.id for item in evidence],
            detail=f"Returned {len(evidence)} evidence item(s).",
        )
