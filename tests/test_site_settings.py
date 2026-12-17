import tempfile
import tomllib
import unittest
from pathlib import Path

from src.frontmatter import SourceError
from src.site_settings import project_settings, save_project_settings, save_site_dark_mode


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
                site_title="A New Journal",
            )

            config = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
            self.assertEqual(config["paths"]["output"], "dist/site")
            self.assertEqual(config["site"]["title"], "A New Journal")
            self.assertEqual(
                config["deploy"],
                {
                    "provider": "cloudflare_pages",
                    "project_name": "f21p",
                    "branch": "main",
                },
            )
            self.assertEqual(settings["project_name"], "f21p")
            self.assertEqual(settings["site_title"], "A New Journal")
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
            self.assertFalse(project_settings(root)["dark_mode"])

    def test_saves_and_validates_site_dark_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_project(Path(temporary))

            self.assertFalse(project_settings(root)["dark_mode"])
            enabled = save_site_dark_mode(root, True)
            self.assertTrue(enabled["dark_mode"])
            config = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
            self.assertTrue(config["site"]["dark_mode"])

            # Saving other settings without dark_mode preserves the theme toggle.
            preserved = save_project_settings(
                root,
                output="dist",
                pages_enabled=False,
                project_name="",
                branch="",
            )
            self.assertTrue(preserved["dark_mode"])

            disabled = save_site_dark_mode(root, False)
            self.assertFalse(disabled["dark_mode"])


if __name__ == "__main__":
    unittest.main()
