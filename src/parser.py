import html
import re
from pathlib import Path

import markdown

from .frontmatter import SourceError, parse_date, require_text, split_source
from .model import ImageReference, Post


HEADING_PATTERN = re.compile(r"^##[ \t]+(.+?)\s*$", re.MULTILINE)
IMAGE_PATTERN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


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
    return markdown.markdown(escaped)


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
    if status not in {"published", "draft"}:
        raise SourceError(f"{source}: 'status' must be 'published' or 'draft'")

    summary_value = metadata.get("summary", "")
    if not isinstance(summary_value, str):
        raise SourceError(f"{source}: 'summary' must be a string")

    short_form = extract_named_section(body, "Short form", source)
    long_form = extract_named_section(body, "Long form", source)
    images = extract_images(body, source)

    return Post(
        title=title,
        date=post_date,
        slug=slug,
        status=status,
        summary=summary_value.strip(),
        short_form=render_markdown(short_form),
        long_form=render_markdown(long_form),
        images=images,
    )
