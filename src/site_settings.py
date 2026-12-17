import copy
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

import tomlkit
from tomlkit.exceptions import ParseError
from tomlkit.items import Table

from .config import load_config, output_directory
from .deployment import validate_pages_target
from .frontmatter import SourceError


def project_settings(project_root: Path) -> dict[str, Any]:
    config = load_config(project_root)
    paths = config.get("paths", {})
    deploy = config.get("deploy", {})
    if not isinstance(paths, dict):
        raise SourceError("config.toml: project requires a [paths] table")
    if not isinstance(deploy, dict):
        deploy = {}
    return {
        "project_dir": str(project_root.resolve()),
        "output": paths.get("output", "build"),
        "pages_enabled": deploy.get("provider") == "cloudflare_pages",
        "project_name": deploy.get("project_name", ""),
        "branch": deploy.get("branch", ""),
    }


def save_project_settings(
    project_root: Path,
    *,
    output: str,
    pages_enabled: bool,
    project_name: str,
    branch: str,
) -> dict[str, Any]:
    root = project_root.resolve()
    config_path = root / "config.toml"
    try:
        document = tomlkit.parse(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ParseError) as exc:
        raise SourceError(f"{config_path}: unable to read project settings: {exc}") from exc

    if not isinstance(output, str) or not output.strip():
        raise SourceError("Build output directory cannot be empty")
    output = output.strip()

    original_config = load_config(root)
    candidate_config = copy.deepcopy(original_config)
    paths = candidate_config.get("paths")
    if not isinstance(paths, dict):
        raise SourceError("config.toml: project requires a [paths] table")
    paths["output"] = output
    output_directory(root, candidate_config)

    if pages_enabled:
        project_name, branch = validate_pages_target(project_name, branch)
        deploy_table = document.get("deploy")
        if deploy_table is None:
            deploy_table = tomlkit.table()
            document["deploy"] = deploy_table
        if not isinstance(deploy_table, Table):
            raise SourceError("config.toml: deploy must be a table")
        deploy_table["provider"] = "cloudflare_pages"
        deploy_table["project_name"] = project_name
        deploy_table["branch"] = branch
    elif isinstance(document.get("deploy"), Table):
        deploy_table = document["deploy"]
        if deploy_table.get("provider") == "cloudflare_pages":
            for key in ("provider", "project_name", "branch"):
                deploy_table.pop(key, None)
            if not deploy_table:
                del document["deploy"]

    paths_table = document.get("paths")
    if not isinstance(paths_table, Table):
        raise SourceError("config.toml: project requires a [paths] table")
    paths_table["output"] = output
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=root,
            prefix=".config.toml.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(tomlkit.dumps(document))
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary_path, stat.S_IMODE(config_path.stat().st_mode))
        os.replace(temporary_path, config_path)
    except OSError as exc:
        raise SourceError(f"{config_path}: unable to save project settings: {exc}") from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return project_settings(root)
