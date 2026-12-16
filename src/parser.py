import html
import re
from pathlib import Path
from urllib.parse import urlsplit

import markdown
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor

from .frontmatter import SourceError, parse_date, require_text, split_source
from .model import ImageReference, MediaReference, Post, Subitem


HEADING_PATTERN = re.compile(r"^##[ \t]+(.+?)\s*$", re.MULTILINE)
IMAGE_PATTERN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
MEDIA_FILENAME_PATTERN = re.compile(r"^[0-9]{5}\.[a-z0-9]+$")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
DOCUMENT_EXTENSIONS = {".html", ".pdf", ".txt"}
SUBITEM_KINDS = {"gallery", "audio", "text", "document"}


class SafeContentTreeprocessor(Treeprocessor):
    def run(self, root):
        for element in root.iter():
            if element.tag == "a":
                href = element.get("href", "").strip()
                scheme = urlsplit(href).scheme.lower()
                unsafe = (
                    scheme not in {"", "http", "https", "mailto", "tel"}
                    or href.startswith(("//", "\\"))
                    or any(ord(char) < 32 for char in href)
                )
                if unsafe:
                    element.tag = "span"
                    element.attrib.clear()
            elif element.tag == "img":
                alt = element.get("alt", "")
                element.tag = "span"
                element.attrib.clear()
                element.text = alt
        return root


class SafeContentExtension(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(
            SafeContentTreeprocessor(md), "safe_content", 15
        )


def extract_named_section(body: str, name: str, source: Path) -> str:
    matches = list(HEADING_PATTERN.finditer(body))

    for index, match in enumerate(matches):
        if match.group(1).strip() == name:
            end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
            section = body[match.end() : end].strip()
            if not section:
                raise SourceError(f"{source}: '## {name}' section is empty")
            return section

    raise SourceError(f"{source}: missing '## {name}' section")


def extract_optional_section(body: str, name: str) -> str:
    matches = list(HEADING_PATTERN.finditer(body))

    for index, match in enumerate(matches):
        if match.group(1).strip() == name:
            end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
            return body[match.end() : end].strip()

    return ""


def extract_images(body: str, source: Path) -> tuple[ImageReference, ...]:
    images_section = extract_optional_section(body, "Images")
    image_references = []

    for alt, filename in IMAGE_PATTERN.findall(images_section):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", filename):
            raise SourceError(
                f"{source}: image filename '{filename}' is not a safe relative path"
            )
        if filename.startswith("/") or ".." in Path(filename).parts:
            raise SourceError(
                f"{source}: image filename '{filename}' must stay inside the media directories"
            )
        if not filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif")):
            raise SourceError(
                f"{source}: image '{filename}' has an unsupported extension"
            )

        image_references.append(
            ImageReference(alt=alt.strip() or "Post image", filename=filename)
        )

    return tuple(image_references)


def render_markdown(source_text: str) -> str:
    escaped = re.sub(
        r"<[^>]*>",
        lambda match: html.escape(match.group(0)),
        source_text,
    )
    return markdown.markdown(escaped, extensions=[SafeContentExtension()])


def _require_item_text(item: dict[str, object], key: str, source: Path) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise SourceError(f"{source}: each item requires a non-empty '{key}'")
    return value.strip()


def _validate_media_filename(value: object, source: Path, kind: str) -> str:
    if not isinstance(value, str) or not MEDIA_FILENAME_PATTERN.fullmatch(value):
        raise SourceError(
            f"{source}: media filenames must use the format 00001.ext"
        )
    asset_number = int(value.split(".", 1)[0])
    if not 1 <= asset_number <= 20_000:
        raise SourceError(f"{source}: media IDs must be between 00001 and 20000")

    extension = Path(value).suffix.lower()
    if kind == "image" and extension not in IMAGE_EXTENSIONS:
        raise SourceError(f"{source}: '{value}' is not a supported image")
    if kind == "audio" and extension != ".mp3":
        raise SourceError(f"{source}: '{value}' is not an MP3 file")
    if kind == "document" and extension not in DOCUMENT_EXTENSIONS:
        raise SourceError(f"{source}: '{value}' is not a supported document")
    return value


def parse_items(value: object, source: Path) -> tuple[Subitem, ...]:
    if not isinstance(value, list) or not value:
        raise SourceError(f"{source}: 'items' must be a non-empty list")

    subitems = []
    for item in value:
        if not isinstance(item, dict):
            raise SourceError(f"{source}: every item must be a YAML mapping")

        kind = item.get("type")
        if not isinstance(kind, str) or kind not in SUBITEM_KINDS:
            raise SourceError(
                f"{source}: item 'type' must be gallery, audio, text, or document"
            )
        title = _require_item_text(item, "title", source)

        if kind == "gallery":
            raw_media = item.get("media")
            if not isinstance(raw_media, list) or not raw_media:
                raise SourceError(f"{source}: gallery items require a non-empty media list")
            media = []
            for entry in raw_media:
                if not isinstance(entry, dict):
                    raise SourceError(
                        f"{source}: gallery media entries must be YAML mappings"
                    )
                filename = _validate_media_filename(entry.get("file"), source, "image")
                alt = entry.get("alt", "")
                if not isinstance(alt, str):
                    raise SourceError(f"{source}: image 'alt' must be a string")
                media.append(MediaReference(filename=filename, alt=alt.strip()))
            subitems.append(
                Subitem(kind="gallery", title=title, media=tuple(media))
            )
        elif kind == "audio":
            filename = _validate_media_filename(item.get("file"), source, "audio")
            subitems.append(Subitem(kind="audio", title=title, filename=filename))
        elif kind == "text":
            text = _require_item_text(item, "text", source)
            subitems.append(
                Subitem(kind="text", title=title, text_html=render_markdown(text))
            )
        else:
            filename = _validate_media_filename(item.get("file"), source, "document")
            subitems.append(Subitem(kind="document", title=title, filename=filename))

    return tuple(subitems)


def parse_post(source: Path) -> Post:
    metadata, body = split_source(source.read_text(encoding="utf-8"), source)

    title = require_text(metadata, "title", source)
    slug = require_text(metadata, "slug", source)
    post_date = parse_date(metadata.get("date"), source)

    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise SourceError(
            f"{source}: 'slug' may contain only lowercase letters, digits, and hyphens"
        )

    status = metadata.get("status", "draft")
    if not isinstance(status, str) or status not in {"published", "draft"}:
        raise SourceError(f"{source}: 'status' must be 'published' or 'draft'")

    summary_value = metadata.get("summary", "")
    if not isinstance(summary_value, str):
        raise SourceError(f"{source}: 'summary' must be a string")

    if "items" in metadata:
        subitems = parse_items(metadata["items"], source)
        short_form = ""
        long_form = ""
        images = ()
    else:
        short_form = extract_named_section(body, "Short form", source)
        long_form = extract_named_section(body, "Long form", source)
        images = extract_images(body, source)
        subitems = (
            Subitem(
                kind="text",
                title="Short form",
                text_html=render_markdown(short_form),
            ),
            Subitem(
                kind="text",
                title="Long form",
                text_html=render_markdown(long_form),
            ),
        )
        if images:
            subitems += (
                Subitem(
                    kind="gallery",
                    title="Images",
                    media=tuple(
                        MediaReference(filename=image.filename, alt=image.alt)
                        for image in images
                    ),
                ),
            )

    return Post(
        title=title,
        date=post_date,
        slug=slug,
        status=status,
        summary=summary_value.strip(),
        short_form=render_markdown(short_form) if short_form else "",
        long_form=render_markdown(long_form) if long_form else "",
        images=images,
        subitems=subitems,
    )
