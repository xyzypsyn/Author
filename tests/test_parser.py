import tempfile
import unittest
from pathlib import Path

from src.frontmatter import SourceError
from src.parser import parse_post


class ParserTests(unittest.TestCase):
    def write_post(self, directory: Path, name: str, text: str) -> Path:
        source = directory / name
        source.write_text(text, encoding="utf-8")
        return source

    def test_published_post_is_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "valid.txt",
                """---
title: Valid post
date: 2026-12-16
slug: valid-post
status: published
---

## Short form

Short text.

## Long form

Long text.
""",
            )

            post = parse_post(source)

            self.assertEqual(post.title, "Valid post")
            self.assertEqual(post.date.isoformat(), "2026-12-16")
            self.assertEqual(post.status, "published")
            self.assertIn("<p>Short text.</p>", post.short_form)

    def test_missing_slug_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "missing-title.txt",
                """---
title: Missing slug
date: 2026-12-16
---

## Short form

Short text.

## Long form

Long text.
""",
            )

            with self.assertRaises(SourceError):
                parse_post(source)

    def test_short_and_long_sections_are_required(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "missing-section.txt",
                """---
title: Missing section
date: 2026-12-16
slug: missing-section
---

## Long form

Long text.
""",
            )

            with self.assertRaises(SourceError):
                parse_post(source)

    def test_html_in_source_is_escaped(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "html.txt",
                """---
title: HTML test
date: 2026-12-16
slug: html-test
---

## Short form

<script>alert("bad")</script>

## Long form

Long text.
""",
            )

            post = parse_post(source)

            self.assertNotIn("<script>", post.short_form)
            self.assertIn("&lt;script&gt;", post.short_form)

    def test_optional_images_are_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "images.txt",
                """---
title: Image test
date: 2026-12-16
slug: image-test
status: published
---

## Short form

Short text.

## Long form

Long text.

## Images

![River at noon](river-noon.jpg)
""",
            )

            post = parse_post(source)

            self.assertEqual(len(post.images), 1)
            self.assertEqual(post.images[0].alt, "River at noon")
            self.assertEqual(post.images[0].filename, "river-noon.jpg")

    def test_parent_directory_image_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "unsafe-image.txt",
                """---
title: Unsafe image
date: 2026-12-16
slug: unsafe-image
status: published
---

## Short form

Short text.

## Long form

Long text.

## Images

![Unsafe](../secret.jpg)
""",
            )

            with self.assertRaises(SourceError):
                parse_post(source)

    def test_structured_items_preserve_order_and_escape_html(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "structured.txt",
                """---
title: Structured post
date: 2026-12-16
slug: structured-post
status: published
items:
  - type: text
    title: Written note
    text: |
      A note with **emphasis**.
      <script>alert("bad")</script>
      [unsafe](javascript:alert%281%29)
      ![remote image](https://example.com/image.jpg)
  - type: gallery
    title: Images
    media:
      - file: 00001.png
        alt: River
  - type: audio
    title: Recording
    file: 00002.mp3
---
""",
            )

            post = parse_post(source)

            self.assertEqual(
                [item.kind for item in post.subitems],
                ["text", "gallery", "audio"],
            )
            self.assertIn("<strong>emphasis</strong>", post.subitems[0].text_html)
            self.assertIn("&lt;script&gt;", post.subitems[0].text_html)
            self.assertNotIn("javascript:", post.subitems[0].text_html)
            self.assertNotIn("<img", post.subitems[0].text_html)
            self.assertEqual(post.subitems[1].media[0].filename, "00001.png")
            self.assertEqual(post.subitems[2].filename, "00002.mp3")

    def test_structured_media_requires_sequential_filename(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "invalid-media.txt",
                """---
title: Invalid media
date: 2026-12-16
slug: invalid-media
items:
  - type: audio
    title: Recording
    file: recording.mp3
---
""",
            )

            with self.assertRaises(SourceError):
                parse_post(source)

    def test_structured_media_id_is_independent_of_deployment_file_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "higher-media-id.txt",
                """---
title: Higher media ID
date: 2026-12-16
slug: higher-media-id
items:
  - type: audio
    title: Recording
    file: 20001.mp3
---
""",
            )

            post = parse_post(source)

            self.assertEqual(post.subitems[0].filename, "20001.mp3")

    def test_untitled_post_and_items_use_timestamp_and_legacy_date_defaults_to_utc(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "untitled.txt",
                """---
date: 2026-12-16
timestamp: 2026-12-16T17:05:06Z
slug: untitled
status: published
items:
  - type: text
    text: Body without a title.
---
""",
            )

            post = parse_post(source)

            self.assertEqual(post.title, "")
            self.assertEqual(post.timestamp.isoformat(), "2026-12-16T17:05:06+00:00")
            self.assertEqual(post.subitems[0].title, "")

            legacy = self.write_post(
                Path(temporary),
                "legacy.txt",
                """---
date: 2026-12-15
slug: legacy
items:
  - type: text
    text: Older date-only post.
---
""",
            )
            legacy_post = parse_post(legacy)
            self.assertEqual(
                legacy_post.timestamp.isoformat(),
                "2026-12-15T00:00:00+00:00",
            )


if __name__ == "__main__":
    unittest.main()
