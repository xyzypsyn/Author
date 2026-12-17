import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.webapp import create_app


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class WebAuthoringTests(unittest.TestCase):
    def test_accessible_author_page_can_create_and_preview_a_post(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "content/posts").mkdir(parents=True)
            (root / "content/media/vv").mkdir(parents=True)
            shutil.copytree(PROJECT_ROOT / "templates", root / "templates")
            shutil.copytree(PROJECT_ROOT / "static", root / "static")
            shutil.copytree(PROJECT_ROOT / "authoring_static", root / "authoring_static")
            (root / "config.toml").write_text(
                """[site]
title = "Test journal"
language = "en"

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
            (root / "content/media/manifest.json").write_text(
                '{"assets": [], "last_allocated_id": 0}',
                encoding="utf-8",
            )

            app = create_app(root)
            app.testing = True
            client = app.test_client()
            page = client.get("/")
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"<h1>Author</h1>", page.data)
            self.assertIn(b"Date and time", page.data)
            self.assertIn(b"Add image gallery", page.data)
            self.assertIn(b"Add YouTube video", page.data)
            self.assertIn(b'aria-live="polite"', page.data)
            self.assertIn(
                "frame-src 'self' https://www.youtube-nocookie.com",
                page.headers["Content-Security-Policy"],
            )
            self.assertEqual(page.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(client.get("/", base_url="http://untrusted.example").status_code, 400)
            empty_posts_page = client.get("/posts")
            self.assertEqual(empty_posts_page.status_code, 200)
            self.assertIn(b"No posts match these filters.", empty_posts_page.data)
            css_response = client.get("/authoring-static/author.css")
            self.assertEqual(css_response.status_code, 200)
            css_response.close()

            with client.session_transaction() as session:
                csrf_token = session["csrf_token"]

            rejected = client.post(
                "/api/posts",
                data={"payload": "{}"},
                content_type="multipart/form-data",
            )
            self.assertEqual(rejected.status_code, 403)

            image_buffer = io.BytesIO()
            Image.new("RGB", (3, 3), "purple").save(image_buffer, format="PNG")
            image_buffer.seek(0)
            payload = {
                "title": "",
                "slug": "web-entry",
                "timestamp": "2026-12-16T17:05:14Z",
                "status": "published",
                "summary": "",
                "items": [
                    {
                        "type": "gallery",
                        "title": "",
                        "media": [{"file_key": "asset-0", "alt": "Purple square"}],
                    },
                    {
                        "type": "youtube",
                        "title": "Unlisted test clip",
                        "video_url": "https://youtu.be/abcdefghijk",
                    },
                ],
            }
            response = client.post(
                "/api/posts",
                data={
                    "csrf_token": csrf_token,
                    "payload": json.dumps(payload),
                    "asset-0": (image_buffer, "purple.png"),
                },
                content_type="multipart/form-data",
            )

            self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
            preview_response = client.get("/preview/")
            self.assertEqual(preview_response.status_code, 200)
            self.assertIn(
                "https://www.youtube-nocookie.com",
                preview_response.headers["Content-Security-Policy"],
            )
            preview_response.close()
            generated = (root / "build/index.html").read_text(encoding="utf-8")
            self.assertIn("12-16-26 17:05:14 UTC", generated)
            self.assertIn('alt="Purple square"', generated)
            self.assertIn(
                'src="https://www.youtube-nocookie.com/embed/abcdefghijk"',
                generated,
            )
            self.assertIn('title="Unlisted test clip"', generated)
            self.assertTrue((root / "content/media/vv/00001.png").is_file())

            draft_payload = {
                "title": "Working draft",
                "slug": "working-draft",
                "timestamp": "2026-12-17T17:05:14Z",
                "status": "draft",
                "summary": "",
                "items": [{"type": "text", "title": "", "html": "<p>Not public yet.</p>"}],
            }
            draft_response = client.post(
                "/api/posts",
                data={
                    "csrf_token": csrf_token,
                    "payload": json.dumps(draft_payload),
                },
                content_type="multipart/form-data",
            )
            self.assertEqual(
                draft_response.status_code,
                201,
                draft_response.get_data(as_text=True),
            )
            public_site = (root / "build/index.html").read_text(encoding="utf-8")
            private_preview = (root / ".author-preview/index.html").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("working-draft", public_site)
            self.assertIn("working-draft", private_preview)
            self.assertIn("Draft preview only", private_preview)

            posts_page = client.get("/posts?q=working&status=draft")
            self.assertEqual(posts_page.status_code, 200)
            self.assertIn(b"Working draft", posts_page.data)
            self.assertNotIn(b"Unlisted test clip", posts_page.data)


if __name__ == "__main__":
    unittest.main()
