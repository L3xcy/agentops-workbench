from pathlib import Path

import pytest

from app.tools.repository import DataAccessError, SyntheticDataRepository


def test_repository_blocks_path_escape(tmp_path: Path) -> None:
    root = tmp_path / "allowed"
    root.mkdir()
    outside = tmp_path / "private.json"
    outside.write_text("{}", encoding="utf-8")
    repository = SyntheticDataRepository(root)

    with pytest.raises(DataAccessError, match="outside"):
        repository.read_json("../private.json")
