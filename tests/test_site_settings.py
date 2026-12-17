import tempfile
import tomllib
import unittest
from pathlib import Path

from src.frontmatter import SourceError
from src.site_settings import project_settings, save_project_settings


class SiteSettingsTests(unittest.TestCase):
    def make_project(self, root: Path) -> Path:
        (root / "config.toml").write_text(
            """[site]
title = "Test journal"

[paths]
posts = "content/posts"
media = "content/media/vv"
media_manifest = "content/media/manifest.json"
templates = "templates"
static = "static"
output = "build"
""",
            encoding="utf-8",
        )
        return root

    def test_saves_output_and_cloudflare_target_to_project_config(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_project(Path(temporary))

            settings = save_project_settings(
                root,
                output="dist/site",
                pages_enabled=True,
                project_name="f21p",
                branch="main",
            )

            config = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
            self.assertEqual(config["paths"]["output"], "dist/site")
            self.assertEqual(
                config["deploy"],
                {
                    "provider": "cloudflare_pages",
                    "project_name": "f21p",
                    "branch": "main",
                },
            )
            self.assertEqual(settings["project_name"], "f21p")
            self.assertTrue(settings["pages_enabled"])

    def test_disabling_pages_removes_only_cloudflare_settings(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_project(Path(temporary))
            save_project_settings(
                root,
                output="release",
                pages_enabled=True,
                project_name="f21p",
                branch="main",
            )

            settings = save_project_settings(
                root,
                output="release",
                pages_enabled=False,
                project_name="",
                branch="",
            )

            config = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
            self.assertNotIn("deploy", config)
            self.assertFalse(settings["pages_enabled"])
            self.assertEqual(settings["output"], "release")

    def test_rejects_output_overlapping_site_sources_without_saving(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_project(Path(temporary))
            original = (root / "config.toml").read_text(encoding="utf-8")

            with self.assertRaisesRegex(SourceError, "must not overlap paths.posts"):
                save_project_settings(
                    root,
                    output="content",
                    pages_enabled=False,
                    project_name="",
                    branch="",
                )

            self.assertEqual(
                (root / "config.toml").read_text(encoding="utf-8"),
                original,
            )
            self.assertEqual(project_settings(root)["output"], "build")


if __name__ == "__main__":
    unittest.main()
