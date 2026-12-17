import re
import shutil
import subprocess
from pathlib import Path

from .builder import build
from .config import load_config, output_directory
from .frontmatter import SourceError


_PROJECT_NAME = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\Z")


def deploy_pages(project_root: Path) -> str:
    root = project_root.resolve()
    config = load_config(root)
    deploy_config = config.get("deploy")
    if not isinstance(deploy_config, dict):
        raise SourceError(
            "config.toml: add a [deploy] table with provider, project_name, and branch"
        )
    if deploy_config.get("provider") != "cloudflare_pages":
        raise SourceError("config.toml: deploy.provider must be 'cloudflare_pages'")

    project_name = deploy_config.get("project_name")
    branch = deploy_config.get("branch")
    if not isinstance(project_name, str) or not _PROJECT_NAME.fullmatch(project_name):
        raise SourceError(
            "config.toml: deploy.project_name must be a lowercase Cloudflare Pages project name"
        )
    if not isinstance(branch, str) or not branch.strip():
        raise SourceError("config.toml: deploy.branch must be a non-empty branch name")

    wrangler = shutil.which("wrangler")
    if wrangler is None:
        raise SourceError(
            "Wrangler CLI was not found in PATH. Install Wrangler and run `wrangler login`."
        )

    build(root)
    output_dir = output_directory(root, config)
    if not output_dir.is_dir():
        raise SourceError(f"{output_dir}: configured build output directory is missing")

    command = [
        wrangler,
        "pages",
        "deploy",
        str(output_dir),
        "--project-name",
        project_name,
        "--branch",
        branch.strip(),
    ]
    try:
        result = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SourceError("Wrangler deployment timed out after 5 minutes") from exc
    except OSError as exc:
        raise SourceError(f"Unable to run Wrangler: {exc}") from exc

    output = "\n".join(
        line.strip()
        for line in (result.stdout, result.stderr)
        if isinstance(line, str) and line.strip()
    )
    if result.returncode:
        detail = output[-6000:] if output else "Wrangler returned no error details."
        raise SourceError(
            f"Wrangler deployment failed with exit code {result.returncode}:\n{detail}"
        )
    return output[-6000:] if output else "Wrangler deployment completed successfully."
