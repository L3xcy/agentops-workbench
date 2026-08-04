from datetime import datetime, timedelta

from app.models import Evidence, Scenario
from app.tools.repository import SyntheticDataRepository


class DeploymentSearchTool:
    name = "get_deployments"

    def __init__(self, repository: SyntheticDataRepository):
        self.repository = repository

    def run(self, scenario: Scenario) -> list[Evidence]:
        records = self.repository.read_json("deployments/deployments.json")
        window_start = scenario.start_time - timedelta(days=2)
        matches = [
            record
            for record in records
            if record["service"] == scenario.service
            and window_start
            <= datetime.fromisoformat(record["completed_at"].replace("Z", "+00:00"))
            <= scenario.end_time
        ]
        return [
            Evidence(
                id=f"DEPLOY-{index:03d}",
                kind="deployment",
                title=f"Deployment {record['version']}",
                summary=(
                    f"{record['service']} version {record['version']} completed with "
                    f"status {record['status']}"
                ),
                source="deployments/deployments.json",
                observed_at=record["completed_at"],
                data=record,
            )
            for index, record in enumerate(matches, start=1)
        ]
