import shutil
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .parser import parse_post


def build(project_root: Path) -> tuple[int, int]:
    config = __import__("src.config", fromlist=["load_config"]).load_config(project_root)
    posts_dir = project_root / config["paths"]["posts"]
    templates_dir = project_root / config["paths"]["templates"]
    static_dir = project_root / config["paths"]["static"]
    output_dir = project_root / config["paths"]["output"]
    images_dir = project_root / config["paths"]["images"]

    parsed_posts = []
    drafts = 0

    for source in sorted(posts_dir.glob("*.txt")):
        post = parse_post(source)
        if post.status == "draft":
            drafts += 1
        else:
            parsed_posts.append(post)

    parsed_posts.sort(key=lambda post: (post.date, post.slug), reverse=True)

    temporary_dir = output_dir.with_name(output_dir.name + ".tmp")
    if temporary_dir.exists():
        shutil.rmtree(temporary_dir)
    temporary_dir.mkdir(parents=True)

    try:
        for post in parsed_posts:
            for image in post.images:
                source_image = images_dir / image.filename
                if not source_image.is_file():
                    raise FileNotFoundError(
                        f"{source_image} referenced by post '{post.slug}'"
                    )

        for post in parsed_posts:
            for image in post.images:
                source_image = images_dir / image.filename
                destination = temporary_dir / "media" / "images" / image.filename
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_image, destination)

        environment = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=select_autoescape(("html", "xml")),
        )
        template = environment.get_template("index.html.jinja")
        rendered = template.render(
            site=config["site"],
            posts=parsed_posts,
            build_year=datetime.now().year,
        )
        (temporary_dir / "index.html").write_text(rendered, encoding="utf-8")

        if static_dir.exists():
            for source in static_dir.iterdir():
                if source.is_file():
                    shutil.copy2(source, temporary_dir / source.name)

        if output_dir.exists():
            shutil.rmtree(output_dir)
        temporary_dir.rename(output_dir)
    except Exception:
        shutil.rmtree(temporary_dir, ignore_errors=True)
        raise

    return len(parsed_posts), drafts
