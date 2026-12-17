import json
import tempfile
import unittest
from pathlib import Path

from src.frontmatter import SourceError
from src.workspaces import select_author_project


def make_project(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "content/posts").mkdir(parents=True)
    (root / "content/media/vv").mkdir(parents=True)
    (root / "templates").mkdir()
    (root / "templates" / "author.html.jinja").touch()
    (root / "templates" / "index.html.jinja").touch()
    (root / "authoring_static").mkdir()
    (root / "static").mkdir()
    (root / "content/media/manifest.json").write_text(
        '{"assets": []}', encoding="utf-8"
    )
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
    return root


class WorkspaceTests(unittest.TestCase):
    def test_selected_project_is_persisted_and_can_be_reopened(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = make_project(root / "first")
            second = make_project(root / "second")
            state_file = root / "config" / "author" / "state.json"

            selected = select_author_project(
                project_dir=first,
                state_file=state_file,
                cwd=root,
            )
            self.assertEqual(selected, first)

            select_author_project(
                project_dir=second,
                state_file=state_file,
                cwd=root,
            )
            state = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(state["last_project"], str(second))
            self.assertEqual(state["recent_projects"], [str(second), str(first)])

            reopened_last = select_author_project(
                state_file=state_file,
                cwd=root,
                interactive=False,
            )
            self.assertEqual(reopened_last, second)

            reopened = select_author_project(
                setup=True,
                state_file=state_file,
                cwd=root,
                interactive=True,
                input_fn=lambda _prompt: "2",
            )
            self.assertEqual(reopened, first)

    def test_setup_requires_interactive_terminal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(SourceError, "interactive terminal"):
                select_author_project(
                    setup=True,
                    state_file=Path(temporary) / "state.json",
                    interactive=False,
                )

    def test_missing_current_and_recent_projects_give_recovery_command(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(SourceError, "author --setup"):
                select_author_project(
                    state_file=root / "state.json",
                    cwd=root,
                    interactive=False,
                )


if __name__ == "__main__":
    unittest.main()
