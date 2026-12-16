import tempfile
import unittest
from pathlib import Path

from src.cli import create_post
from src.frontmatter import SourceError


class AddPostTests(unittest.TestCase):
    def test_create_post_writes_structured_text_record(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            destination = create_post(
                root,
                title="A new entry",
                slug="a-new-entry",
                post_date="2026-12-16",
                status="draft",
                summary="A summary.",
                text="Imported **text**.",
                item_title="Imported text",
            )

            source = destination.read_text(encoding="utf-8")
            self.assertTrue(destination.name.endswith("-a-new-entry.txt"))
            self.assertIn("title: A new entry", source)
            self.assertIn("type: text", source)
            self.assertIn("text: Imported **text**.", source)

    def test_create_post_rejects_duplicate_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            kwargs = {
                "title": "A new entry",
                "slug": "a-new-entry",
                "post_date": "2026-12-16",
                "status": "draft",
                "summary": "",
                "text": "Text.",
                "item_title": "Text",
            }
            create_post(root, **kwargs)
            with self.assertRaises(SourceError):
                create_post(root, **kwargs)


if __name__ == "__main__":
    unittest.main()
