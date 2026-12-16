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

    def test_missing_required_field_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_post(
                Path(temporary),
                "missing-title.txt",
                """---
date: 2026-12-16
slug: missing-title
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


if __name__ == "__main__":
    unittest.main()
