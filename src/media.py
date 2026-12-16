import json
import re
from pathlib import Path
from typing import Any

from .frontmatter import SourceError
from .parser import DOCUMENT_EXTENSIONS, IMAGE_EXTENSIONS, MEDIA_FILENAME_PATTERN


MANIFEST_KINDS = {"image", "audio", "document"}
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_manifest(path: Path) -> dict[str, dict[str, str]]:
    try:
        manifest: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SourceError(f"{path}: unable to read media manifest: {exc}") from exc

    if not isinstance(manifest, dict) or not isinstance(manifest.get("assets"), list):
        raise SourceError(f"{path}: manifest must contain an 'assets' list")

    assets: dict[str, dict[str, str]] = {}
    ids: set[str] = set()
    for asset in manifest["assets"]:
        if not isinstance(asset, dict):
            raise SourceError(f"{path}: every manifest asset must be an object")

        filename = asset.get("file")
        kind = asset.get("type")
        title = asset.get("title")
        post = asset.get("post")
        if not isinstance(filename, str) or not MEDIA_FILENAME_PATTERN.fullmatch(filename):
            raise SourceError(f"{path}: asset filenames must use the format 00001.ext")
        if filename in assets:
            raise SourceError(f"{path}: duplicate asset filename '{filename}'")
        asset_id = filename.split(".", 1)[0]
        if not 1 <= int(asset_id) <= 20_000:
            raise SourceError(f"{path}: media IDs must be between 00001 and 20000")
        if asset_id in ids:
            raise SourceError(f"{path}: asset number '{asset_id}' is assigned more than once")
        ids.add(asset_id)
        if not isinstance(kind, str) or kind not in MANIFEST_KINDS:
            raise SourceError(f"{path}: '{filename}' has an invalid asset type")
        if not isinstance(title, str) or not title.strip():
            raise SourceError(f"{path}: '{filename}' requires a title")
        if not isinstance(post, str) or not SLUG_PATTERN.fullmatch(post):
            raise SourceError(f"{path}: '{filename}' requires a valid post slug")

        extension = Path(filename).suffix.lower()
        if kind == "image" and extension not in IMAGE_EXTENSIONS:
            raise SourceError(f"{path}: '{filename}' type must be 'image'")
        if kind == "audio" and extension != ".mp3":
            raise SourceError(f"{path}: '{filename}' type must be 'audio'")
        if kind == "document" and extension not in DOCUMENT_EXTENSIONS:
            raise SourceError(f"{path}: '{filename}' type must be 'document'")

        assets[filename] = {
            "type": kind,
            "title": title.strip(),
            "post": post,
        }

    return assets
