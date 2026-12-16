from pathlib import Path
from typing import Any

import tomllib


def load_config(project_root: Path) -> dict[str, Any]:
    with (project_root / "config.toml").open("rb") as handle:
        return tomllib.load(handle)
