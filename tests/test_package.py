import tomllib
from pathlib import Path

import qtdv


def test_version_matches_pyproject():
    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert qtdv.__version__ == project["version"]
