import json
import re
import shutil
import subprocess
from pathlib import Path

from .builder import build
from .config import load_config, output_directory
from .frontmatter import SourceError


_PROJECT_NAME = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\Z")


def validate_pages_target(project_name: object, branch: object) -> tuple[str, str]:
    if not isinstance(project_name, str) or not _PROJECT_NAME.fullmatch(project_name):
        raise SourceError(
            "Cloudflare Pages project name must contain lowercase letters, digits, or hyphens"
        )
    if not isinstance(branch, str) or not branch.strip():
        raise SourceError("Cloudflare Pages production branch must not be empty")
    return project_name, branch.strip()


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

    try:
        project_name, branch = validate_pages_target(
            deploy_config.get("project_name"),
            deploy_config.get("branch"),
        )
    except SourceError as exc:
        raise SourceError(f"config.toml: invalid Cloudflare Pages target: {exc}") from exc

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
        branch,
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


def list_pages_projects(project_root: Path) -> list[dict[str, str]]:
    root = project_root.resolve()
    wrangler = shutil.which("wrangler")
    if wrangler is None:
        raise SourceError(
            "Wrangler CLI was not found in PATH. Install Wrangler and run `wrangler login`."
        )
    try:
        result = subprocess.run(
            [wrangler, "pages", "project", "list", "--json"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SourceError("Wrangler project listing timed out after 30 seconds") from exc
    except OSError as exc:
        raise SourceError(f"Unable to run Wrangler: {exc}") from exc

    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise SourceError(
            "Wrangler could not list Pages projects. Run `wrangler login` first."
            + (f"\n{detail[-4000:]}" if detail else "")
        )
    try:
        value = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SourceError("Wrangler returned invalid JSON while listing projects") from exc

    if isinstance(value, dict):
        for key in ("projects", "result", "data"):
            if isinstance(value.get(key), list):
                value = value[key]
                break
    if not isinstance(value, list):
        raise SourceError("Wrangler returned an unexpected Pages project list")

    projects: dict[str, dict[str, str]] = {}
    for item in value:
        if not isinstance(item, dict):
            continue
        name = item.get(
            "name",
            item.get("project_name", item.get("Project Name")),
        )
        branch = item.get(
            "production_branch",
            item.get(
                "productionBranch",
                item.get("Production Branch", ""),
            ),
        )
        if isinstance(name, str) and name:
            projects[name] = {
                "name": name,
                "production_branch": branch if isinstance(branch, str) else "",
            }
    return [projects[name] for name in sorted(projects)]
