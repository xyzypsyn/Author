# Static Site Generator

A local-first Python tool for turning dated post records and local media into a
consistent static journal. The build creates one `index.html` with a native
`<details>` entry per post. Each entry contains an ordered list of uniform
subitems, rendered from structured source rather than hand-maintained HTML.

## Set up, build, and test

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/python generator.py build
.venv/bin/python -m unittest discover -s tests -v
```

Generated files go to `build/`; only this directory should be deployed. The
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
---
```

Post and item titles are optional. Gallery `alt` text remains available for
accessibility but is not shown as a visible caption by default. A gallery item
can have one optional title for the whole image set.

Supported item types are `text`, `gallery`, `audio`, and `document`. Documents
may be `.txt`, `.pdf`, or `.html`. HTML and text documents are rendered inside
the post subitem; PDF documents remain links.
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
exceed 24,000,000 bytes (24 MB); the build rejects an oversized output file.

## A-U-T-H-O-R local authoring app

Start the browser-based authoring tool with:

```bash
.venv/bin/python generator.py author
```

For the full step-by-step workflow and media limits, see
[QUICKSTART.md](QUICKSTART.md).

It opens at `http://127.0.0.1:8765/` and listens only on the local computer.
The form supports optional post/item titles, UTC timestamps, rich-text paste,
ordered text/gallery/audio/document items, multiple images per gallery, and
generated-site preview. Plain-text `[code]...[/code]` blocks are preserved as
code; pasted HTML is sanitized. Drafts are excluded from the generated preview.
To preview a post there, mark it **Published**; this only updates the local
site, and deployment remains a separate step.

JPEG, PNG, WebP, and GIF are imported as-is. BMP, TIFF, HEIC/HEIF, and AVIF
images are converted to WebP. Multi-frame images in formats being converted
are rejected rather than silently dropping frames. Each upload is limited to
24,000,000 bytes; the resulting deployment is also checked by the build.

The authoring app installs with the project dependencies above; it requires
Flask, Pillow, and pillow-heif in addition to the generator libraries.

## Authoring API

The structured post record and media manifest are the source of truth. The
local app calls `src.authoring.create_post()` to allocate IDs without reuse and
update the post and manifest. It calls the existing build path for preview
rather than maintaining a second site renderer. Human-readable dates are
displayed as `MM-DD-YY HH:MM:SS UTC`; post IDs and filenames retain full ISO
dates to avoid ambiguity.

The site title is configured in `[site]` in `config.toml`. Optional `email` and
`phone` values add mail and call links to the header; leave them unset if the
site should not publish contact details.

## Commands

```bash
.venv/bin/python generator.py build
.venv/bin/python generator.py clean
.venv/bin/python generator.py add-post --title "New entry" --slug new-entry --text "Entry text."
.venv/bin/python generator.py author
```

The generated site is still deployed from `build/`; the authoring app is a
local tool and is not included in the deployed site.
