import json
from pathlib import Path
from typing import Any

from app.models import Scenario


class DataAccessError(RuntimeError):
    """Raised when synthetic evidence cannot be read safely."""


class SyntheticDataRepository:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _safe_path(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        if not candidate.is_relative_to(self.root):
            raise DataAccessError("Requested path is outside the synthetic data directory.")
        if not candidate.is_file():
            raise DataAccessError(f"Synthetic data file does not exist: {relative}")
        return candidate

    def read_json(self, relative: str) -> Any:
        try:
            return json.loads(self._safe_path(relative).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DataAccessError(f"Unable to read JSON data: {relative}") from exc

    def read_json_lines(self, relative: str) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        try:
            for line in self._safe_path(relative).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    records.append(json.loads(line))
        except (OSError, json.JSONDecodeError) as exc:
            raise DataAccessError(f"Unable to read JSONL data: {relative}") from exc
        return records

    def read_text(self, relative: str) -> str:
        try:
            return self._safe_path(relative).read_text(encoding="utf-8")
        except OSError as exc:
            raise DataAccessError(f"Unable to read text data: {relative}") from exc

    def list_runbooks(self) -> list[Path]:
        directory = (self.root / "runbooks").resolve()
        if not directory.is_relative_to(self.root):
            raise DataAccessError("Runbook directory is outside the synthetic data root.")
        return sorted(path for path in directory.glob("*.md") if path.is_file())

    def scenarios(self) -> list[Scenario]:
        return [Scenario.model_validate(item) for item in self.read_json("scenarios.json")]

    def scenario(self, scenario_id: str) -> Scenario:
        for scenario in self.scenarios():
            if scenario.id == scenario_id:
                return scenario
        raise DataAccessError(f"Unknown scenario: {scenario_id}")
