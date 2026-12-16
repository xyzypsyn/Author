import argparse
import shutil
import sys
from pathlib import Path

from .builder import build
from .frontmatter import SourceError


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="generator",
        description="Build the local static site.",
    )
    parser.add_argument("command", choices=["build", "clean"])
    args = parser.parse_args(argv)

    if args.command == "clean":
        output_dir = PROJECT_ROOT / "build"
        shutil.rmtree(output_dir, ignore_errors=True)
        print("Removed build/")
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
