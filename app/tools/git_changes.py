from app.models import Evidence, Scenario
from app.tools.repository import SyntheticDataRepository


class GitChangeTool:
    name = "inspect_git_changes"

    def __init__(self, repository: SyntheticDataRepository):
        self.repository = repository

    def run(self, scenario: Scenario, commit_ids: set[str]) -> list[Evidence]:
        records = self.repository.read_json("git/changes.json")
        matches = [
            record
            for record in records
            if record["service"] == scenario.service and record["commit"] in commit_ids
        ]
        return [
            Evidence(
                id=f"GIT-{index:03d}",
                kind="git_change",
                title=f"Commit {record['commit']}: {record['message']}",
                summary=record["diff_summary"],
                source="git/changes.json",
                observed_at=record["authored_at"],
                data=record,
            )
            for index, record in enumerate(matches, start=1)
        ]
