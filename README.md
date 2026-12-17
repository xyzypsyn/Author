# Static Site Generator

A local-first Python tool for turning dated post records and local media into a
consistent static journal. The build creates an `index.html` with the five
newest posts and generates static archive pages for older posts. Each entry
contains ordered subitems rendered from structured source rather than
hand-maintained HTML.

## Set up, build, and test

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/python generator.py build
.venv/bin/python -m unittest discover -s tests -v
```

Generated files go to `build/`; only this directory should be deployed. The
five newest published posts appear on the front page. “Load older posts” fetches
the next static archive page without a backend; without JavaScript, the same
link opens that archive page normally. The page has a compact journal header,
grouped image galleries with a keyboard-operable lightbox, and native audio
controls.

## Post format

Posts are UTF-8 `.txt` files under `content/posts/` with YAML front matter.
New posts use an ordered `items` list:

```yaml
---
title: "A day by the river"
date: 2026-12-16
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

Supported item types are `text`, `gallery`, `audio`, and `document`. Documents
may be `.txt`, `.pdf`, or `.html`. HTML documents are linked as downloads rather
than injected into the page; PDF and text documents open as regular links.
Text is Markdown-rendered with raw HTML escaped.

Older posts using `## Short form`, `## Long form`, and an optional `## Images`
section remain supported. New content should use `items` so the generated
subitem structure is consistent.

## Media IDs and manifest

Put media in `content/media/vv/`, named with a five-digit ID and extension:
`00001.jpg`, `00002.mp3`, and so on. The ID is permanent: do not rename or
reuse it when a post changes. Add every asset to `content/media/manifest.json`
with its type, descriptive title, and owning post slug. The manifest is the
asset registry a future GUI should update when importing files; allocation
should use the next unused numeric ID. Builds verify registered assets,
references, type, and post ownership, then copy only published, referenced
assets to `build/vv/`.

The site must stay below the hosting account's file limit. Keep the manifest
and generated output lean; each published asset and any generated page counts
toward that limit. The build rejects output over the configurable
`build.max_files` limit (20,000 by default); leave headroom for platform
requirements when setting a lower operational target.

## Authoring and GUI direction

The structured post record and media manifest are the source of truth. A GUI
should edit these records, allocate IDs without reuse, preview the same
generated subitem components, and call the build rather than writing its own
HTML. Human-readable dates are displayed as `MM-DD-YY`; post IDs and
filenames retain full ISO dates to avoid ambiguity.

Set the site title, email address, and phone number on Author's Settings page.
The title appears in the page header and browser tab; optional email and phone
values add contact links to the generated site's top bar. Leave either contact
field blank to omit its link. These values are saved in `[site]` in
`config.toml`.

## Commands

```bash
python generator.py build
python generator.py clean
```
