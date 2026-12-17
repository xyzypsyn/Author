# Author

A local-first authoring tool for creating and publishing a static journal from
dated posts and local media. The build creates one `index.html` with a native
`<details>` entry per post. Each entry contains an ordered list of uniform
subitems, rendered from structured source rather than hand-maintained HTML.

## Set up, build, and test

Python 3.12 or newer is required. Use `python3` if it points to a compatible
version (for example, Python 3.14 on some Ubuntu systems).

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/python generator.py build
.venv/bin/python -m unittest discover -s tests -v
```

Generated files go to the configured `[paths].output` directory (default
`build/`); deploy only that output directory. The
newest published post is initially open. The page has a compact journal
header, consistent date disclosures, grouped image galleries with a keyboard
operable lightbox, and native audio controls. Posts remain readable without
JavaScript.

## Post format

Posts are UTF-8 `.txt` files under `content/posts/` with YAML front matter.
New posts receive a UTC timestamp with second precision. The generated
disclosure displays the date and 24-hour time, including seconds; legacy
date-only posts are treated as midnight UTC.
New posts use an ordered `items` list:

```yaml
---
title: "A day by the river"
timestamp: "2026-12-16T16:30:23Z"
slug: river-day
status: published
summary: "A short preview."
items:
  - type: text
    title: "A note"
    text: |
      Text supports **Markdown** and ordinary links.
  - type: gallery
    title: "River photographs"
    media:
      - file: "00001.jpg"
        alt: "The river at noon"
  - type: audio
    title: "Field recording"
    file: "00002.mp3"
  - type: document
    title: "Long-form document"
    file: "00003.pdf"
  - type: youtube
    title: "Unlisted video"
    video_id: "abcdefghijk"
---
```

Post and item titles are optional. Gallery `alt` text remains available for
accessibility but is not shown as a visible caption by default. A gallery item
can have one optional title for the whole image set.

Supported item types are `text`, `gallery`, `audio`, `document`, and `youtube`.
Documents may be `.txt`, `.pdf`, or `.html`. HTML and text documents are
rendered inside the post subitem; PDF documents remain links. YouTube items
store a validated video ID and embed it through YouTube's `youtube-nocookie.com`
privacy-enhanced domain. Set the video's visibility to **Unlisted** in YouTube;
Author does not upload videos or change their visibility. Unlisted videos can
be watched by anyone with the link, and playback still contacts YouTube.
Text is Markdown-rendered with raw HTML escaped.
Clipboard HTML supplied through the authoring API is sanitized and rendered
with a restricted set of semantic formatting tags.

Older posts using `## Short form`, `## Long form`, and an optional `## Images`
section remain supported. New content should use `items` so the generated
subitem structure is consistent.

## Media IDs and manifest

Put media in `content/media/vv/`, named with a five-digit ID and extension:
`00001.jpg`, `00002.mp3`, and so on. The ID is permanent: do not rename or
reuse it when a post changes. Add every asset to `content/media/manifest.json`
with its type, descriptive title, and owning post slug. The manifest is the
asset registry the local authoring app updates when importing files; allocation
uses the next unused numeric ID. The authoring API records
`last_allocated_id` so deleted assets do not make an ID available for reuse.
Builds verify registered assets, references, type, and post ownership, then
copy only published, referenced assets to `build/vv/`. Every file in
`content/media/vv/` must be registered; the build rejects unregistered or
incorrectly named files.

The site must stay below the hosting account's file limit. Keep the manifest
and generated output lean; each published asset and any generated page counts
toward that limit. The build rejects output over the configurable
`build.max_files` limit (20,000 by default); leave headroom for platform
requirements when setting a lower operational target. No deployed file may
exceed 26,214,400 bytes (25 MiB); the build rejects an oversized output file.

## Author app

Start the terminal menu from the site project directory with:

```bash
.venv/bin/author
```

Choose the browser editor from the menu, or open it directly with
`.venv/bin/author --gui` (`-g`). Use **Settings** in the browser to configure the
build output and optional Wrangler deployment.

For the full step-by-step workflow and media limits, see
[QUICKSTART.md](QUICKSTART.md).
For a separate local blog project, updates, backups, and deployment notes, see
[USER_GUIDE.md](USER_GUIDE.md).
For planned usability and packaging work, see [ROADMAP.md](ROADMAP.md).

Run `author` for the terminal menu, or `author --gui` / `author -g` to open the
browser app directly. `--project-dir /path/to/site` selects a project and can
initialize a new or empty directory when starting the menu or GUI. The browser
listens only on the local computer at `http://127.0.0.1:8765/`. Author
remembers the last selected project and offers `author --setup` to choose or
initialize another. Workspace paths are persisted in
`$XDG_CONFIG_HOME/author/state.json` (normally `~/.config/author/state.json`);
post content stays in the project files. Use the browser Settings page to
configure the output directory and Wrangler Pages target.
The form supports optional post/item titles, UTC timestamps, rich-text paste,
ordered text/gallery/audio/document/YouTube items, multiple images per
gallery, and a local preview that includes drafts. Plain-text
`[code]...[/code]` blocks are preserved as code; pasted HTML is sanitized.
Drafts appear in the Author preview with a warning but are excluded from
`build/`, the directory used for deployment. Saving in the browser builds the
published site and refreshes the draft-inclusive local preview; the post
library separately lists, searches, previews, and edits posts.
Use **Browse existing posts** to search, preview, and edit entries. Editing
preserves each post slug and existing media IDs; a successful edit saves a
recoverable source and manifest snapshot under `.author-history/`. Open
**Revision history** from an edit form to restore an earlier version. **Media
audit** reports unregistered, missing, unreferenced, and misowned media without
deleting anything.

JPEG, PNG, WebP, and GIF are imported as-is. BMP, TIFF, HEIC/HEIF, and AVIF
images are converted to WebP. Multi-frame images in formats being converted
are rejected rather than silently dropping frames. Each upload is limited to
26,214,400 bytes (25 MiB); the resulting deployment is also checked by the
build.
YouTube links are embedded using `youtube-nocookie.com`; video upload and
visibility are managed separately in YouTube.

The authoring app installs with the project dependencies above; it uses Flask,
Pillow, pillow-heif, and tomlkit in addition to the generator libraries.

## Authoring API

The structured post record and media manifest are the source of truth. The
local app calls `src.authoring.create_post()` and `src.authoring.update_post()`
to allocate IDs without reuse and update posts and the manifest. It uses the
same builder for the deployable `build/` output and a separate draft-inclusive
`.author-preview/`, rather than maintaining a second site renderer.
Human-readable dates are displayed as `MM-DD-YY HH:MM:SS UTC`; post IDs and
filenames retain full ISO dates to avoid ambiguity.

The CLI can export and edit complete structured records. Exported YAML contains
the post metadata and ordered items; existing assets use `file` references, and
new assets can use `path` values relative to the YAML file:

```bash
.venv/bin/author list
.venv/bin/author export my-post --output my-post.yaml
.venv/bin/author edit my-post --file my-post.yaml
.venv/bin/author history my-post
.venv/bin/author restore my-post REVISION_ID --yes
.venv/bin/author media-audit
.venv/bin/author add-post --file another-post.yaml
.venv/bin/author preview
.venv/bin/author deploy
```

Keep the exported `_revision` field in the YAML; edits based on a stale export
are rejected. Restoring also snapshots the current state and retains newer
registered assets in the manifest, so newly imported media remains registered
and IDs are never reused. Edits and restores retain the slug and never delete
media files. Permanent post/media deletion is not part of the current editing
workflow. Cloudflare deployment is a separate, explicit action available
through the browser after saving or with `author deploy` from the CLI.

The site title is configured in `[site]` in `config.toml`. Optional `email` and
`phone` values add mail and call links to the header; leave them unset if the
site should not publish contact details.

## Commands

```bash
.venv/bin/python generator.py build
.venv/bin/python generator.py clean
.venv/bin/python generator.py add-post --title "New entry" --slug new-entry --text "Entry text."
.venv/bin/author
.venv/bin/author --help
```

The generated site is deployed from the configured output directory (default
`build/`); the authoring app is a local tool and is not included in the
deployed site.
