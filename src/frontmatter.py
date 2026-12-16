import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml


SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class SourceError(ValueError):
    """Raised when a source post cannot be built safely."""


def split_source(text: str, source: Path) -> tuple[dict[str, Any], str]:
    if not text.startswith("---"):
        raise SourceError(f"{source}: front matter must start with '---'")

    parts = text.splitlines()
    if len(parts) < 3 or parts[0].strip() != "---":
        raise SourceError(f"{source}: front matter must start with '---'")

    try:
        end_index = parts.index("---", 1)
    except ValueError as exc:
        raise SourceError(
            f"{source}: front matter must end with '---'"
        ) from exc

    yaml_text = "\n".join(parts[1:end_index])
    body = "\n".join(parts[end_index + 1 :]).lstrip("\n")

    try:
        metadata = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        raise SourceError(f"{source}: invalid YAML front matter: {exc}") from exc

    if not isinstance(metadata, dict):
        raise SourceError(f"{source}: front matter must be a YAML mapping")

    return metadata, body


def parse_date(value: Any, source: Path) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value

    if not isinstance(value, str):
        raise SourceError(f"{source}: 'date' must use YYYY-MM-DD format")

    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise SourceError(f"{source}: 'date' must use YYYY-MM-DD format") from exc


def require_text(metadata: dict[str, Any], field: str, source: Path) -> str:
    value = metadata.get(field)
    if not isinstance(value, str) or not value.strip():
        raise SourceError(f"{source}: required '{field}' field is missing or empty")
    return value.strip()
