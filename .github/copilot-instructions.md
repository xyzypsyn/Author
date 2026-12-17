# Repository Instructions

## Build and test

Use the project virtual environment; the project requires Python 3.12+.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

- Build: `.venv/bin/python generator.py build`
- Clean generated output: `.venv/bin/python generator.py clean`
- Start Author: `.venv/bin/author`
- Create a text post: `.venv/bin/python generator.py add-post --title "New entry" --slug new-entry --text "Entry text."`
- Run all tests: `.venv/bin/python -m unittest discover -s tests -v`
- Run one test: `.venv/bin/python -m unittest tests.test_parser.ParserTests.test_structured_items_preserve_order_and_escape_html -v`
- Discover test names with `-k`, for example: `.venv/bin/python -m unittest discover -s tests -k parser -v`

Deploy only `build/`. The build must leave an existing output unchanged when validation or rendering fails.

## Architecture

This is a dependency-light static site generator implemented in Python:

- `generator.py` is the executable entry point.
- `src/cli.py` provides `build`, `clean`, `add-post`, and `author` commands.
- `src/config.py` loads `config.toml` with `tomllib`.
- `src/frontmatter.py` splits UTF-8 post files and validates YAML/front-matter types and dates.
- `src/parser.py` converts post metadata and Markdown body content into immutable dataclasses in `src/model.py`.
- `src/media.py` validates `content/media/manifest.json`.
- `src/authoring.py` is the shared local authoring/import API used by the CLI and local browser app; it stages post/media changes, assigns media IDs, and updates the manifest.
- `src/workspaces.py` validates Author-compatible project folders and persists recent paths in the per-user XDG configuration directory; it must not store post content or credentials there.
- `src/image_import.py` validates uploaded image data and converts BMP/TIFF/HEIC/HEIF/AVIF into WebP.
- `src/webapp.py` provides the loopback-only authoring app; `templates/author.html.jinja` and `authoring_static/` contain its accessible UI.
- `src/builder.py` is the build orchestrator: parses and validates every post, validates media ownership and references, renders Jinja, copies static assets, enforces the file limit, and performs an atomic output replacement.
- `templates/index.html.jinja` renders the deployable site; `templates/author.html.jinja` renders the local authoring UI.
- `static/z.css` and `static/z.js` are copied verbatim into `build/`; `z.js` is progressive enhancement for the native HTML `<dialog>` lightbox.
- `content/posts/*.txt` are post source records.
- `content/media/vv/` and `content/media/manifest.json` are the media source and registry.

The build reads all posts, including drafts, for validation. It publishes only `status: published` posts, sorted by descending UTC timestamp and then slug. The newest published post is rendered open; older posts remain closed. The final output is reproducible and has no external fonts or analytics; explicitly authored YouTube embeds are the only remote media.

## Post and media conventions

New posts use YAML front matter and an ordered `items` list:

- `text`: Markdown text rendered into HTML with raw HTML escaped and unsafe links/images removed; the authoring API also accepts sanitized clipboard HTML.
- `gallery`: ordered media entries with `file` and `alt`.
- `audio`: one MP3 `file`.
- `document`: a TXT or HTML `file` is rendered as subitem content; PDF remains a link.
- `youtube`: validated 11-character video ID; render only through `youtube-nocookie.com`, never arbitrary iframe URLs.

Legacy posts with `## Short form`, `## Long form`, and optional `## Images` sections remain supported and are converted into the same subitem model. Preserve this compatibility when changing the parser.

Posts require a lowercase hyphenated `slug` and a UTC timestamp (or legacy ISO `date`, interpreted as midnight UTC). Post titles and item titles are optional. `status` is `published` or `draft` and defaults to `draft`. Duplicate slugs are rejected.

Every structured media filename uses a five-digit ID and supported extension, for example `00001.png` or `00002.mp3`. IDs range from `00001` through `20000`, are never reused, and refer to files directly under `content/media/vv/`. `manifest.json` tracks `last_allocated_id` as a high-water mark. Every media file must have a matching manifest entry containing `file`, `type`, and owning-post `post` slug; the asset `title` can default to its filename.

Build media validation applies to every post, but only media referenced by published posts is copied to `build/vv/`. The build rejects missing, duplicate, mismatched, or unregistered assets, any deployed file over 26,214,400 bytes (25 MiB), and output above `build.max_files` (20,000 by default).

## Key implementation patterns

- Source validation raises `src.frontmatter.SourceError` with a source-post or manifest path in the message. `src.cli.main` formats these and missing-file failures as user-facing build errors.
- Models and subitem references are frozen dataclasses/tuples; preserve item ordering and immutability.
- The parser is the validation boundary for post structure and media filename/type rules. The builder additionally verifies file existence and manifest ownership.
- New post creation and media import should go through `src.authoring.create_post()` so manifest updates, ID allocation, file-size checks, and post records stay consistent.
- Build into `build.tmp`, verify the file count, then replace `build` with backup-and-rollback semantics. Do not write directly into the live `build/` directory.
- Template rendering uses Jinja autoescape. `text_html` is intentionally marked `safe` only after `render_markdown()` has escaped source HTML and sanitized generated links and images.
- Disclosures display UTC timestamps as `MM-DD-YY HH:MM:SS`; HTML IDs use full `YYYY-MM-DD` dates. Image alt text is for accessibility and is not shown as a caption.
- Keep native post `<details>`, `<img>`, and `<audio>` behavior usable without JavaScript. `z.js` should remain a progressive enhancement.
- Test fixtures in `tests/` use temporary project trees for builder behavior and `unittest` stdlib assertions. Add parser cases alongside `tests/test_parser.py` and build/output cases alongside `tests/test_builder.py`.
