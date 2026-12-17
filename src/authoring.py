import json
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .config import load_config
from .frontmatter import SourceError
from .frontmatter import parse_timestamp
from .limits import MAX_DEPLOYED_FILE_BYTES
from .media import load_manifest
from .parser import (
    DOCUMENT_EXTENSIONS,
    IMAGE_EXTENSIONS,
    MEDIA_FILENAME_PATTERN,
    parse_post,
)
from .youtube import extract_youtube_video_id


SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _read_manifest(path: Path) -> tuple[dict[str, Any], dict[str, dict[str, str]]]:
    if not path.exists():
        return {"assets": [], "last_allocated_id": 0}, {}
    try:
        manifest: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SourceError(f"{path}: unable to read media manifest: {exc}") from exc

    assets = load_manifest(path)
    if not isinstance(manifest, dict):
        raise SourceError(f"{path}: manifest must be a JSON object")
    manifest.setdefault("last_allocated_id", 0)
    return manifest, assets


def _asset_kind(path: Path) -> str:
    extension = path.suffix.lower()
    if extension in IMAGE_EXTENSIONS:
        return "image"
    if extension == ".mp3":
        return "audio"
    if extension in DOCUMENT_EXTENSIONS:
        return "document"
    raise SourceError(f"{path}: unsupported media extension '{extension}'")


def _allocate_media(
    item: dict[str, Any],
    post_slug: str,
    last_id: int,
) -> tuple[dict[str, Any], list[tuple[Path, str, dict[str, str]]], int]:
    kind = item.get("type")
    title = item.get("title", "")
    if title is None:
        title = ""
    if kind not in {"gallery", "audio", "document"}:
        raise SourceError("media item type must be gallery, audio, or document")
    if not isinstance(title, str):
        raise SourceError("item 'title' must be a string")
    title = title.strip()

    staged_assets: list[tuple[Path, str, dict[str, str]]] = []

    def assign(source_value: Any, expected_kind: str, alt: str = "") -> str:
        nonlocal last_id
        if not isinstance(source_value, (str, Path)):
            raise SourceError(f"{kind} media requires a source file path")
        source = Path(source_value).expanduser()
        if not source.is_file():
            raise SourceError(f"{source}: media source file does not exist")
        if _asset_kind(source) != expected_kind:
            raise SourceError(f"{source}: file type does not match {expected_kind}")
        size = source.stat().st_size
        if size > MAX_DEPLOYED_FILE_BYTES:
            raise SourceError(
                f"{source}: {size} bytes exceeds the "
                f"{MAX_DEPLOYED_FILE_BYTES}-byte deployment limit"
            )

        last_id += 1
        if last_id > 20_000:
            raise SourceError("media ID limit reached (00001 through 20000)")
        filename = f"{last_id:05d}{source.suffix.lower()}"
        if MEDIA_FILENAME_PATTERN.fullmatch(filename) is None:
            raise SourceError(f"{source}: media filenames must use the format 00001.ext")
        staged_assets.append(
            (
                source,
                filename,
                {
                    "file": filename,
                    "type": expected_kind,
                    "title": alt or title or filename,
                    "post": post_slug,
                },
            )
        )
        return filename

    item_copy = {"type": kind}
    if title:
        item_copy["title"] = title
    if kind == "gallery":
        media = item.get("media")
        if not isinstance(media, list) or not media:
            raise SourceError("gallery items require a non-empty media list")
        item_copy["media"] = []
        for entry in media:
            if not isinstance(entry, dict):
                raise SourceError("gallery media entries must be mappings")
            alt_value = entry.get("alt", "")
            if not isinstance(alt_value, str):
                raise SourceError("gallery image alt text must be a string")
            filename = assign(entry.get("path"), "image", alt_value.strip())
            item_copy["media"].append(
                {"file": filename, "alt": alt_value.strip()}
            )
    else:
        expected_kind = "audio" if kind == "audio" else "document"
        item_copy["file"] = assign(item.get("path"), expected_kind)

    return item_copy, staged_assets, last_id


def create_post(
    project_root: Path,
    *,
    title: str | None = None,
    slug: str,
    post_date: str | None = None,
    timestamp: str | datetime | None = None,
    status: str = "draft",
    summary: str = "",
    items: list[dict[str, Any]],
) -> Path:
    """Create a post and import its media as one rollback-capable operation.

    Text items accept either Markdown in ``text`` or clipboard HTML in ``html``.
    Gallery entries contain ``path`` and optional ``alt``; audio and document
    items contain a ``path``. Paths may be strings or pathlib.Path instances.
    """
    if title is None:
        title = ""
    if not isinstance(title, str):
        raise SourceError("title must be a string")
    if not isinstance(slug, str) or SLUG_PATTERN.fullmatch(slug) is None:
        raise SourceError("slug may contain only lowercase letters, digits, and hyphens")
    if post_date is not None and not isinstance(post_date, str):
        raise SourceError("date must use YYYY-MM-DD format")
    if timestamp is None and post_date is None:
        parsed_timestamp = datetime.now(timezone.utc).replace(microsecond=0)
    else:
        parsed_timestamp = parse_timestamp(
            timestamp,
            post_date,
            project_root / "new-post",
        )
    post_date = parsed_timestamp.date().isoformat()
    timestamp_text = parsed_timestamp.isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )
    if not isinstance(status, str) or status not in {"published", "draft"}:
        raise SourceError("status must be 'published' or 'draft'")
    if not isinstance(summary, str):
        raise SourceError("summary must be a string")
    if not isinstance(items, list) or not items:
        raise SourceError("a post requires at least one item")

    config_path = project_root / "config.toml"
    configured_paths = (
        load_config(project_root).get("paths", {}) if config_path.exists() else {}
    )
    posts_dir = project_root / configured_paths.get("posts", "content/posts")
    media_dir = project_root / configured_paths.get("media", "content/media/vv")
    manifest_path = project_root / configured_paths.get(
        "media_manifest", "content/media/manifest.json"
    )
    posts_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    destination = posts_dir / f"{post_date}-{slug}.txt"
    if destination.exists():
        raise SourceError(f"{destination}: post file already exists")

    for existing_source in sorted(posts_dir.glob("*.txt")):
        if parse_post(existing_source).slug == slug:
            raise SourceError(f"{existing_source}: slug '{slug}' is already in use")

    manifest, registered_assets = _read_manifest(manifest_path)
    max_used_id = max(
        (int(filename.split(".", 1)[0]) for filename in registered_assets),
        default=0,
    )
    for source in media_dir.iterdir():
        if source.is_file() and (
            match := re.fullmatch(r"([0-9]{5})\.[A-Za-z0-9]+", source.name)
        ):
            max_used_id = max(max_used_id, int(match.group(1)))
    high_water = max(manifest.get("last_allocated_id", 0), max_used_id)

    normalized_items: list[dict[str, Any]] = []
    staged_assets: list[tuple[Path, str, dict[str, str]]] = []
    for item in items:
        if not isinstance(item, dict):
            raise SourceError("every post item must be a mapping")
        kind = item.get("type")
        if kind == "text":
            item_title = item.get("title", "")
            if item_title is None:
                item_title = ""
            if not isinstance(item_title, str):
                raise SourceError("item 'title' must be a string")
            has_text = "text" in item
            has_html = "html" in item
            if has_text == has_html:
                raise SourceError("text items require exactly one of 'text' or 'html'")
            key = "text" if has_text else "html"
            content = item[key]
            if not isinstance(content, str) or not content.strip():
                raise SourceError(f"text item '{key}' cannot be empty")
            normalized_item = {"type": "text", key: content}
            if item_title.strip():
                normalized_item["title"] = item_title.strip()
            normalized_items.append(normalized_item)
        elif kind == "youtube":
            item_title = item.get("title", "")
            if item_title is None:
                item_title = ""
            if not isinstance(item_title, str):
                raise SourceError("item 'title' must be a string")
            normalized_item = {
                "type": "youtube",
                "video_id": extract_youtube_video_id(
                    item.get("video_id"),
                    f"post '{slug}' YouTube item",
                ),
            }
            if item_title.strip():
                normalized_item["title"] = item_title.strip()
            normalized_items.append(normalized_item)
        else:
            normalized, imported, high_water = _allocate_media(item, slug, high_water)
            normalized_items.append(normalized)
            staged_assets.extend(imported)

    metadata = {
        "title": title.strip(),
        "date": post_date,
        "timestamp": timestamp_text,
        "slug": slug,
        "status": status,
        "summary": summary.strip(),
        "items": normalized_items,
    }
    if not metadata["title"]:
        del metadata["title"]
    post_text = f"---\n{yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True).strip()}\n---\n"

    manifest["last_allocated_id"] = high_water
    manifest_assets = manifest["assets"]
    manifest_assets.extend(asset for _, _, asset in staged_assets)
    staged_manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"

    stage_dir = Path(tempfile.mkdtemp(prefix=".authoring-", dir=project_root))
    try:
        stage_post = stage_dir / "post.txt"
        stage_manifest = stage_dir / "manifest.json"
        manifest_backup = stage_dir / "manifest.backup"
        stage_media_dir = stage_dir / "media"
        stage_media_dir.mkdir()
        stage_post.write_text(post_text, encoding="utf-8")
        stage_manifest.write_text(staged_manifest_text, encoding="utf-8")
        parse_post(stage_post)

        for source, filename, _ in staged_assets:
            staged_file = stage_media_dir / filename
            shutil.copyfile(source, staged_file)
            if staged_file.stat().st_size > MAX_DEPLOYED_FILE_BYTES:
                raise SourceError(
                    f"{source}: copied file exceeds the "
                    f"{MAX_DEPLOYED_FILE_BYTES}-byte deployment limit"
                )
            if (media_dir / filename).exists():
                raise SourceError(f"{media_dir / filename}: media ID is already in use")

        if manifest_path.exists():
            shutil.copy2(manifest_path, manifest_backup)
        committed_media: list[Path] = []
        manifest_committed = False
        post_committed = False
        try:
            for _, filename, _ in staged_assets:
                target = media_dir / filename
                target.parent.mkdir(parents=True, exist_ok=True)
                staged_file = stage_media_dir / filename
                if target.exists():
                    raise SourceError(f"{target}: media ID is already in use")
                staged_file.replace(target)
                committed_media.append(target)
            stage_manifest.replace(manifest_path)
            manifest_committed = True
            stage_post.replace(destination)
            post_committed = True
        except Exception:
            if post_committed and destination.exists():
                destination.unlink()
            if manifest_committed:
                if manifest_backup.exists():
                    manifest_backup.replace(manifest_path)
                elif manifest_path.exists():
                    manifest_path.unlink()
            for path in committed_media:
                if path.exists():
                    path.unlink()
            raise
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)

    return destination
