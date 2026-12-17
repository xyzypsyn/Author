import json
import os
import tempfile
from pathlib import Path
from typing import Callable

from .config import load_config
from .frontmatter import SourceError


WORKSPACE_STATE_VERSION = 1
MAX_RECENT_PROJECTS = 10


def workspace_state_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME")
    if config_home:
        return Path(config_home).expanduser() / "author" / "state.json"
    return Path.home() / ".config" / "author" / "state.json"


def load_workspace_state(path: Path | None = None) -> dict[str, object]:
    state_path = path or workspace_state_path()
    if not state_path.exists():
        return {"version": WORKSPACE_STATE_VERSION, "last_project": None, "recent_projects": []}

    try:
        value = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SourceError(f"{state_path}: unable to read Author settings: {exc}") from exc

    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value.get("version") != WORKSPACE_STATE_VERSION
    ):
        raise SourceError(f"{state_path}: unsupported or invalid Author settings format")

    last_project = value.get("last_project")
    recent_projects = value.get("recent_projects")
    if last_project is not None and not _is_absolute_path(last_project):
        raise SourceError(f"{state_path}: last_project must be an absolute path")
    if not isinstance(recent_projects, list) or not all(
        _is_absolute_path(project) for project in recent_projects
    ):
        raise SourceError(f"{state_path}: recent_projects must be absolute paths")

    return {
        "version": WORKSPACE_STATE_VERSION,
        "last_project": last_project,
        "recent_projects": recent_projects[:MAX_RECENT_PROJECTS],
    }


def remember_workspace(project_root: Path, path: Path | None = None) -> None:
    state_path = path or workspace_state_path()
    state = load_workspace_state(state_path)
    project = str(project_root.resolve())
    recent = [project, *(item for item in state["recent_projects"] if item != project)]
    updated = {
        "version": WORKSPACE_STATE_VERSION,
        "last_project": project,
        "recent_projects": recent[:MAX_RECENT_PROJECTS],
    }

    state_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=state_path.parent,
            prefix=f".{state_path.name}.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            json.dump(updated, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, state_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def validate_author_project(project_root: Path) -> Path:
    root = project_root.expanduser().resolve()
    if not root.is_dir():
        raise SourceError(f"{root}: project directory does not exist")

    try:
        config = load_config(root)
    except (OSError, ValueError) as exc:
        raise SourceError(f"{root / 'config.toml'}: unable to load project: {exc}") from exc

    paths = config.get("paths")
    if not isinstance(paths, dict):
        raise SourceError(f"{root / 'config.toml'}: project requires a [paths] table")
    required_path_keys = ("posts", "media", "media_manifest", "templates", "static")
    missing_keys = [key for key in required_path_keys if not isinstance(paths.get(key), str)]
    if missing_keys:
        raise SourceError(
            f"{root / 'config.toml'}: missing path settings: {', '.join(missing_keys)}"
        )

    required_directories = (
        root / paths["posts"],
        root / paths["media"],
        root / paths["templates"],
        root / paths["static"],
        root / "authoring_static",
    )
    required_files = (
        root / paths["media_manifest"],
        root / "templates" / "author.html.jinja",
        root / paths["templates"] / "index.html.jinja",
    )
    missing_directories = [path for path in required_directories if not path.is_dir()]
    missing_files = [path for path in required_files if not path.is_file()]
    missing = [*missing_directories, *missing_files]
    if missing:
        relatives = ", ".join(_relative_or_absolute(path, root) for path in missing)
        raise SourceError(f"{root}: not an Author project; missing {relatives}")
    return root


def _is_absolute_path(value: object) -> bool:
    return isinstance(value, str) and Path(value).is_absolute()


def _relative_or_absolute(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def select_author_project(
    *,
    project_dir: Path | None = None,
    setup: bool = False,
    state_file: Path | None = None,
    cwd: Path | None = None,
    interactive: bool = False,
    input_fn: Callable[[str], str] = input,
) -> Path:
    if setup and project_dir is not None:
        raise SourceError("--setup and --project-dir cannot be used together")
    if setup and not interactive:
        raise SourceError("`author --setup` requires an interactive terminal")

    state = load_workspace_state(state_file)
    if project_dir is not None:
        selected = validate_author_project(project_dir)
    elif setup:
        selected = validate_author_project(
            _prompt_for_project(state, input_fn=input_fn, cwd=cwd or Path.cwd())
        )
    else:
        current = cwd or Path.cwd()
        try:
            selected = validate_author_project(current)
        except SourceError:
            last_project = state["last_project"]
            if isinstance(last_project, str):
                try:
                    selected = validate_author_project(Path(last_project))
                except SourceError:
                    if not interactive:
                        raise SourceError(
                            "No current or remembered Author project is available. "
                            "Run `author --setup` or pass `--project-dir`."
                        )
                    selected = validate_author_project(
                        _prompt_for_project(state, input_fn=input_fn, cwd=current)
                    )
            elif interactive:
                selected = validate_author_project(
                    _prompt_for_project(state, input_fn=input_fn, cwd=current)
                )
            else:
                raise SourceError(
                    "No current or remembered Author project is available. "
                    "Run `author --setup` or pass `--project-dir`."
                )

    remember_workspace(selected, state_file)
    return selected


def _prompt_for_project(
    state: dict[str, object],
    *,
    input_fn: Callable[[str], str],
    cwd: Path,
) -> Path:
    recent_projects = state["recent_projects"]
    assert isinstance(recent_projects, list)
    if recent_projects:
        print("Recent Author projects:")
        for index, project in enumerate(recent_projects, start=1):
            print(f"  {index}. {project}")
        print("Enter a number to reopen one, or type another project path.")

    answer = input_fn("Project path (blank to cancel): ").strip()
    if not answer:
        raise SourceError("Project selection cancelled.")
    if answer.isdecimal() and 1 <= int(answer) <= len(recent_projects):
        return Path(recent_projects[int(answer) - 1])
    path = Path(answer).expanduser()
    return path if path.is_absolute() else cwd / path
