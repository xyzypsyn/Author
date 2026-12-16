import re
from datetime import date, datetime, time, timezone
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


def parse_timestamp(timestamp_value: Any, date_value: Any, source: Path) -> datetime:
    if timestamp_value is None:
        post_date = parse_date(date_value, source)
        return datetime.combine(post_date, time.min, tzinfo=timezone.utc)

    if isinstance(timestamp_value, datetime):
        parsed = timestamp_value
    elif isinstance(timestamp_value, str):
        if not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
            timestamp_value,
        ):
            raise SourceError(
                f"{source}: 'timestamp' must be ISO 8601 with seconds and a timezone"
            )
        try:
            parsed = datetime.fromisoformat(timestamp_value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise SourceError(
                f"{source}: 'timestamp' must be a valid ISO 8601 date-time"
            ) from exc
    else:
        raise SourceError(
            f"{source}: 'timestamp' must be ISO 8601 with seconds and a timezone"
        )

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise SourceError(f"{source}: 'timestamp' must include a timezone")
    parsed = parsed.astimezone(timezone.utc).replace(microsecond=0)

    if date_value is not None and parse_date(date_value, source) != parsed.date():
        raise SourceError(f"{source}: 'date' must match the UTC date in 'timestamp'")
    return parsed


def require_text(metadata: dict[str, Any], field: str, source: Path) -> str:
    value = metadata.get(field)
    if not isinstance(value, str) or not value.strip():
        raise SourceError(f"{source}: required '{field}' field is missing or empty")
    return value.strip()
