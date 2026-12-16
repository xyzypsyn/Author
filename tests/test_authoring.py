import json
import tempfile
import unittest
from pathlib import Path

from src.authoring import create_post
from src.frontmatter import SourceError
from src.parser import parse_post


class AuthoringTests(unittest.TestCase):
    def test_create_post_imports_multiple_files_and_sanitizes_pasted_html(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            photo_one = root / "photo one.png"
            photo_two = root / "photo two.jpg"
            recording = root / "recording.mp3"
            photo_one.write_bytes(b"png")
            photo_two.write_bytes(b"jpg")
            recording.write_bytes(b"mp3")

            destination = create_post(
                root,
                title="Imported post",
                slug="imported-post",
                post_date="2026-12-16",
                items=[
                    {
                        "type": "text",
                        "title": "Pasted content",
                        "html": (
                            "<p><strong>Bold</strong> <u>underlined</u></p>"
                            "<pre><code>copied code</code></pre>"
                            "<script>unsafe()</script>"
                        ),
                    },
                    {
                        "type": "gallery",
                        "title": "Photos",
                        "media": [
                            {"path": photo_one, "alt": "First photo"},
                            {"path": photo_two, "alt": "Second photo"},
                        ],
                    },
                    {
                        "type": "audio",
                        "title": "Recording",
                        "path": recording,
                    },
                ],
            )

            post = parse_post(destination)
            self.assertIn("<strong>Bold</strong>", post.subitems[0].text_html)
            self.assertIn("<u>underlined</u>", post.subitems[0].text_html)
            self.assertIn("<pre><code>copied code</code></pre>", post.subitems[0].text_html)
            self.assertNotIn("unsafe()", post.subitems[0].text_html)
            self.assertEqual(
                [media.filename for media in post.subitems[1].media],
                ["00001.png", "00002.jpg"],
            )
            self.assertEqual(post.subitems[2].filename, "00003.mp3")
            manifest = json.loads(
                (root / "content/media/manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["last_allocated_id"], 3)
            self.assertEqual(len(manifest["assets"]), 3)
            self.assertTrue((root / "content/media/vv/00001.png").is_file())
            self.assertTrue((root / "content/media/vv/00002.jpg").is_file())
            self.assertTrue((root / "content/media/vv/00003.mp3").is_file())

    def test_deleted_media_id_is_not_reused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first_photo = root / "first.png"
            second_photo = root / "second.png"
            first_photo.write_bytes(b"first")
            second_photo.write_bytes(b"second")

            create_post(
                root,
                title="First",
                slug="first",
                post_date="2026-12-15",
                items=[
                    {
                        "type": "gallery",
                        "title": "Photo",
                        "media": [{"path": first_photo}],
                    }
                ],
            )
            manifest_path = root / "content/media/manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["assets"] = []
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            (root / "content/media/vv/00001.png").unlink()

            second_post = create_post(
                root,
                title="Second",
                slug="second",
                post_date="2026-12-16",
                items=[
                    {
                        "type": "gallery",
                        "title": "Photo",
                        "media": [{"path": second_photo}],
                    }
                ],
            )

            self.assertEqual(
                parse_post(second_post).subitems[0].media[0].filename,
                "00002.png",
            )

    def test_post_and_item_titles_are_optional_and_timestamp_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            destination = create_post(
                root,
                slug="untitled-entry",
                timestamp="2026-12-16T17:05:06Z",
                items=[
                    {"type": "text", "text": "Text without an item title."},
                ],
            )

            post = parse_post(destination)
            self.assertEqual(post.title, "")
            self.assertEqual(post.timestamp.isoformat(), "2026-12-16T17:05:06+00:00")
            self.assertEqual(post.subitems[0].title, "")

    def test_oversized_media_is_rejected_before_files_are_added(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            oversized = root / "large.png"
            with oversized.open("wb") as handle:
                handle.truncate(24_000_001)

            with self.assertRaisesRegex(SourceError, "24000000-byte deployment limit"):
                create_post(
                    root,
                    title="Too large",
                    slug="too-large",
                    post_date="2026-12-16",
                    items=[
                        {
                            "type": "gallery",
                            "title": "Large photo",
                            "media": [{"path": oversized}],
                        }
                    ],
                )

            self.assertFalse((root / "content/media/vv/00001.png").exists())
            self.assertFalse((root / "content/posts/2026-12-16-too-large.txt").exists())

    def test_invalid_later_attachment_does_not_commit_earlier_attachment(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            valid_photo = root / "photo.png"
            invalid_file = root / "notes.md"
            valid_photo.write_bytes(b"png")
            invalid_file.write_text("not media", encoding="utf-8")

            with self.assertRaises(SourceError):
                create_post(
                    root,
                    title="Invalid import",
                    slug="invalid-import",
                    post_date="2026-12-16",
                    items=[
                        {
                            "type": "gallery",
                            "title": "Photos",
                            "media": [{"path": valid_photo}],
                        },
                        {
                            "type": "audio",
                            "title": "Invalid audio",
                            "path": invalid_file,
                        },
                    ],
                )

            media_dir = root / "content/media/vv"
            self.assertFalse(any(media_dir.iterdir()))
            self.assertFalse((root / "content/media/manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
