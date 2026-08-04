from datetime import datetime

from app.models import Evidence, Scenario
from app.tools.repository import SyntheticDataRepository


class LogSearchTool:
    name = "search_logs"

    def __init__(self, repository: SyntheticDataRepository):
        self.repository = repository

    def run(self, scenario: Scenario) -> list[Evidence]:
        records = self.repository.read_json_lines(f"logs/{scenario.id}.jsonl")
        keywords = [value.casefold() for value in scenario.log_keywords]
        matches = []
        for record in records:
            timestamp = datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00"))
            text = record["message"].casefold()
            if (
                record["service"] == scenario.service
                and scenario.start_time <= timestamp <= scenario.end_time
                and any(keyword in text for keyword in keywords)
            ):
                matches.append(record)

        return [
            Evidence(
                id=f"LOG-{index:03d}",
                kind="log",
                title=f"{record['level']} from {record['service']}",
                summary=record["message"],
                source=f"{record['source']}:{record['line']}",
                observed_at=record["timestamp"],
                data={"service": record["service"], "level": record["level"]},
            )
            for index, record in enumerate(matches, start=1)
        ]
