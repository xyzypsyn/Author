import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.cli import author_main, create_post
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

    def test_author_command_targets_selected_project(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "content/posts").mkdir(parents=True)
            (root / "content/media/vv").mkdir(parents=True)
            (root / "templates").mkdir()
            (root / "templates" / "index.html.jinja").touch()
            (root / "templates" / "author.html.jinja").touch()
            (root / "authoring_static").mkdir()
            (root / "static").mkdir()
            (root / "config.toml").write_text(
                """[paths]
posts = "content/posts"
media = "content/media/vv"
media_manifest = "content/media/manifest.json"
templates = "templates"
static = "static"
output = "build"
""",
                encoding="utf-8",
            )
            (root / "content/media/manifest.json").write_text(
                '{"assets": []}', encoding="utf-8"
            )
            state_path = root / "settings" / "state.json"

            with (
                patch("src.cli.workspace_state_path", return_value=state_path),
                patch("src.webapp.run_authoring_app") as run_app,
            ):
                result = author_main(["--project-dir", str(root), "--port", "8766"])

            self.assertEqual(result, 0)
            run_app.assert_called_once_with(root, port=8766)
            self.assertTrue(state_path.is_file())


if __name__ == "__main__":
    unittest.main()
