import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

from .authoring import create_post as create_authored_post
from .builder import build
from .frontmatter import SourceError
from .workspaces import select_author_project, workspace_state_path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def author_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="author",
        description="Open the local browser-based authoring app.",
    )
    project_group = parser.add_mutually_exclusive_group()
    project_group.add_argument(
        "--project-dir",
        type=Path,
        help="open this project directory",
    )
    project_group.add_argument(
        "--setup",
        action="store_true",
        help="choose or reopen an Author project",
    )
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    try:
        project_root = select_author_project(
            project_dir=args.project_dir,
            setup=args.setup,
            state_file=workspace_state_path(),
            interactive=sys.stdin.isatty(),
        )
        from .webapp import run_authoring_app

        run_authoring_app(project_root, port=args.port)
    except (OSError, SourceError, ValueError) as exc:
        print(f"Author failed: {exc}", file=sys.stderr)
        return 1
    return 0


def create_post(
    project_root: Path,
    *,
    title: str = "",
    slug: str,
    post_date: str | None = None,
    timestamp: str | datetime | None = None,
    status: str,
    summary: str,
    text: str,
    item_title: str | None = None,
) -> Path:
    text_item = {"type": "text", "text": text}
    if item_title:
        text_item["title"] = item_title
    return create_authored_post(
        project_root,
        title=title,
        slug=slug,
        post_date=post_date,
        timestamp=timestamp,
        status=status,
        summary=summary,
        items=[text_item],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="generator",
        description="Build the local static site.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("build", help="Build the local static site")
    subparsers.add_parser("clean", help="Remove generated output")
    author_parser = subparsers.add_parser(
        "author",
        help="Open the local browser-based authoring tool",
    )
    author_parser.add_argument("--port", type=int, default=8765)

    add_parser = subparsers.add_parser("add-post", help="Create a structured text post")
    add_parser.add_argument("--title", default="")
    add_parser.add_argument("--slug", required=True)
    add_parser.add_argument("--date", dest="post_date")
    add_parser.add_argument(
        "--timestamp",
        help="UTC ISO timestamp with seconds, for example 2026-12-16T16:30:23Z",
    )
    add_parser.add_argument("--status", choices=["published", "draft"], default="draft")
    add_parser.add_argument("--summary", default="")
    add_parser.add_argument("--item-title")
    text_group = add_parser.add_mutually_exclusive_group(required=True)
    text_group.add_argument("--text")
    text_group.add_argument("--text-file", type=Path)
    args = parser.parse_args(argv)

    if args.command == "clean":
        for output_dir in (PROJECT_ROOT / "build", PROJECT_ROOT / ".author-preview"):
            shutil.rmtree(output_dir, ignore_errors=True)
        print("Removed build/ and the local Author preview.")
        return 0
    if args.command == "author":
        from .webapp import run_authoring_app

        try:
            run_authoring_app(PROJECT_ROOT, port=args.port)
        except (OSError, ValueError) as exc:
            print(f"Authoring tool failed: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.command == "add-post":
        try:
            text = args.text
            if args.text_file is not None:
                text = args.text_file.read_text(encoding="utf-8")
            destination = create_post(
                PROJECT_ROOT,
                title=args.title,
                slug=args.slug,
                post_date=args.post_date,
                timestamp=args.timestamp,
                status=args.status,
                summary=args.summary,
                text=text,
                item_title=args.item_title,
            )
        except (SourceError, OSError) as exc:
            print(f"Add post failed: {exc}", file=sys.stderr)
            return 1
        print(f"Created {destination.relative_to(PROJECT_ROOT)}")
        return 0

    try:
        published, drafts = build(PROJECT_ROOT)
    except SourceError as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"Build failed: missing file or directory: {exc}", file=sys.stderr)
        return 1

    print(f"Built {published} published post(s); skipped {drafts} draft(s).")
    return 0
