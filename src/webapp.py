import hmac
import json
import secrets
import tempfile
import threading
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
)
from werkzeug.exceptions import HTTPException

from .authoring import create_post
from .builder import build
from .config import load_config
from .frontmatter import SourceError
from .image_import import normalize_image
from .limits import MAX_DEPLOYED_FILE_BYTES
from .parser import parse_post
from .youtube import extract_youtube_video_id


DOCUMENT_EXTENSIONS = {".html", ".pdf", ".txt"}


def create_app(project_root: Path) -> Flask:
    project_root = project_root.resolve()
    app = Flask(
        __name__,
        template_folder=str(project_root / "templates"),
        static_folder=str(project_root / "authoring_static"),
        static_url_path="/authoring-static",
    )
    app.secret_key = secrets.token_bytes(32)
    app.config.update(
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )

    preview_dir = project_root / ".author-preview"
    project_config = load_config(project_root)
    site_title = project_config.get("site", {}).get("title", "Journal")
    posts_dir = project_root / project_config.get("paths", {}).get(
        "posts", "content/posts"
    )

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        if request.path.startswith("/api/"):
            return jsonify(error=str(error.name)), error.code
        return error

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; frame-src 'self' https://www.youtube-nocookie.com; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'self'",
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    @app.get("/")
    def authoring_page():
        token = session.setdefault("csrf_token", secrets.token_urlsafe(32))
        return render_template(
            "author.html.jinja",
            csrf_token=token,
            site_title=site_title,
            project_root=project_root,
        )

    @app.get("/posts")
    def posts_page():
        query = request.args.get("q", "").strip()
        status_filter = request.args.get("status", "all")
        if status_filter not in {"all", "published", "draft"}:
            abort(400)

        posts = []
        parse_errors = []
        for source in sorted(posts_dir.glob("*.txt")):
            try:
                posts.append(parse_post(source))
            except (SourceError, OSError, UnicodeError) as exc:
                parse_errors.append(str(exc))

        posts.sort(key=lambda post: (post.timestamp, post.slug), reverse=True)
        normalized_query = query.casefold()
        filtered_posts = [
            post
            for post in posts
            if (status_filter == "all" or post.status == status_filter)
            and (
                not normalized_query
                or normalized_query in post.title.casefold()
                or normalized_query in post.slug.casefold()
                or normalized_query in post.summary.casefold()
            )
        ]
        return render_template(
            "posts.html.jinja",
            posts=filtered_posts,
            query=query,
            status_filter=status_filter,
            parse_errors=parse_errors,
            project_root=project_root,
        )

    @app.post("/api/posts")
    def save_post():
        origin = request.headers.get("Origin")
        if origin and urlsplit(origin).netloc != request.host:
            abort(403)

        expected_token = session.get("csrf_token", "")
        supplied_token = request.form.get("csrf_token", "")
        if not expected_token or not hmac.compare_digest(expected_token, supplied_token):
            abort(403)

        try:
            payload = json.loads(request.form["payload"])
            if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                raise SourceError("The submitted post must include an items list.")
            if not payload["items"]:
                raise SourceError("Add at least one content item.")

            with tempfile.TemporaryDirectory(prefix="site-author-") as temporary:
                temporary_dir = Path(temporary)
                normalized_items = []
                upload_index = 0

                def get_upload(file_key: str, kind: str) -> Path:
                    nonlocal upload_index
                    if not isinstance(file_key, str) or not file_key:
                        raise SourceError("A selected file is missing from the upload.")
                    upload = request.files.get(file_key)
                    if upload is None or not upload.filename:
                        raise SourceError("A selected file is missing from the upload.")
                    suffix = Path(upload.filename).suffix.lower()
                    if not suffix:
                        raise SourceError(f"{upload.filename}: file extension is required.")

                    path = temporary_dir / f"upload-{upload_index}{suffix}"
                    upload_index += 1
                    upload.save(path)
                    if path.stat().st_size > MAX_DEPLOYED_FILE_BYTES:
                        raise SourceError(
                            f"{upload.filename}: file exceeds the "
                            f"{MAX_DEPLOYED_FILE_BYTES}-byte deployment limit."
                        )

                    if kind == "image":
                        return normalize_image(path, temporary_dir)
                    if kind == "audio" and suffix != ".mp3":
                        raise SourceError(f"{upload.filename}: audio must be an MP3.")
                    if kind == "document" and suffix not in DOCUMENT_EXTENSIONS:
                        raise SourceError(
                            f"{upload.filename}: documents must be TXT, PDF, or HTML."
                        )
                    return path

                for item in payload["items"]:
                    if not isinstance(item, dict):
                        raise SourceError("Every content item must be an object.")
                    item_type = item.get("type")
                    title = item.get("title", "")
                    if title is None:
                        title = ""
                    if not isinstance(title, str):
                        raise SourceError("Item titles must be text.")

                    if item_type == "text":
                        html_source = item.get("html")
                        if not isinstance(html_source, str) or not html_source.strip():
                            raise SourceError("Text items cannot be empty.")
                        normalized_items.append(
                            {"type": "text", "title": title, "html": html_source}
                        )
                    elif item_type == "gallery":
                        media = item.get("media")
                        if not isinstance(media, list) or not media:
                            raise SourceError("Choose at least one image for each gallery.")
                        normalized_media = []
                        for image in media:
                            if not isinstance(image, dict):
                                raise SourceError("Gallery images must be objects.")
                            alt = image.get("alt", "")
                            if not isinstance(alt, str):
                                raise SourceError("Image alt text must be text.")
                            normalized_media.append(
                                {
                                    "path": get_upload(image.get("file_key"), "image"),
                                    "alt": alt,
                                }
                            )
                        normalized_items.append(
                            {"type": "gallery", "title": title, "media": normalized_media}
                        )
                    elif item_type in {"audio", "document"}:
                        path = get_upload(item.get("file_key"), item_type)
                        normalized_items.append(
                            {"type": item_type, "title": title, "path": path}
                        )
                    elif item_type == "youtube":
                        video_id = extract_youtube_video_id(
                            item.get("video_url"),
                            "YouTube video",
                        )
                        normalized_items.append(
                            {"type": "youtube", "title": title, "video_id": video_id}
                        )
                    else:
                        raise SourceError(f"Unsupported content item type: {item_type}")

                post_path = create_post(
                    project_root,
                    title=payload.get("title", ""),
                    slug=payload.get("slug", ""),
                    timestamp=payload.get("timestamp"),
                    status=payload.get("status", "draft"),
                    summary=payload.get("summary", ""),
                    items=normalized_items,
                )

            try:
                published, drafts = build(project_root)
            except (SourceError, FileNotFoundError) as exc:
                return jsonify(
                    saved=True,
                    post=post_path.relative_to(project_root).as_posix(),
                    build_error=str(exc),
                ), 422

            try:
                build(project_root, include_drafts=True)
            except (SourceError, FileNotFoundError) as exc:
                return jsonify(
                    saved=True,
                    post=post_path.relative_to(project_root).as_posix(),
                    published=published,
                    drafts=drafts,
                    preview_error=str(exc),
                ), 422

            return jsonify(
                saved=True,
                post=post_path.relative_to(project_root).as_posix(),
                published=published,
                drafts=drafts,
                preview="/preview/",
            ), 201
        except KeyError as exc:
            return jsonify(error=f"Missing form field: {exc.args[0]}"), 400
        except (json.JSONDecodeError, SourceError, OSError, TypeError, ValueError) as exc:
            return jsonify(error=str(exc)), 400

    @app.get("/preview")
    def preview_redirect():
        return redirect("/preview/")

    @app.get("/preview/")
    def preview_index():
        try:
            build(project_root, include_drafts=True)
        except (SourceError, OSError, UnicodeError) as exc:
            return render_template("author_error.html.jinja", message=str(exc)), 422
        return send_from_directory(preview_dir, "index.html")

    @app.get("/preview/<path:filename>")
    def preview_asset(filename: str):
        return send_from_directory(preview_dir, filename)

    return app


def run_authoring_app(project_root: Path, port: int = 8765) -> None:
    if not 1 <= port <= 65_535:
        raise ValueError("port must be between 1 and 65535")
    url = f"http://127.0.0.1:{port}/"
    threading.Timer(0.8, lambda: webbrowser.open_new_tab(url)).start()
    create_app(project_root).run(
        host="127.0.0.1",
        port=port,
        debug=False,
        use_reloader=False,
    )
