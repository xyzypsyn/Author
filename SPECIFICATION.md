# Static Site Generator Specification

## Purpose and current scope

This local-first Python program turns dated post records and local media into
a static journal for Cloudflare Pages. The current build creates one
`index.html` with one native `<details>` entry per post. Posts contain ordered
subitems rendered through a shared template and stylesheet. The generated
content does not depend on JavaScript. A local `z.js` script adds the
prototype-inspired image lightbox as progressive enhancement.

Implemented subitems are text, image gallery, MP3 audio, and document link.
YouTube embeds, local serving, and a graphical authoring tool are future work,
not build-time requirements.

## Repository layout

```text
content/
  posts/                  # UTF-8 .txt records
  media/
    vv/                   # sequentially named source media
    manifest.json         # media ID registry
src/                      # parser, models, build and CLI
templates/index.html.jinja
static/z.css
static/z.js
tests/
build/                    # generated output; deploy this directory only
```

## Post records

Each `.txt` post has YAML front matter. The required fields are `title`,
`date` (ISO `YYYY-MM-DD`), and a unique lowercase `slug`. `status` may be
`published` or `draft` and defaults to `draft`; `summary` is optional.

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
      Text supports **Markdown** and links.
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

Supported item types:

- `text`: Markdown source rendered with raw HTML escaped.
- `gallery`: ordered list of images with per-image alt text.
- `audio`: one `.mp3` rendered using native browser controls.
- `document`: a `.txt`, `.pdf`, or `.html` file linked from the post. HTML files
  are downloaded rather than embedded or injected into the journal page.

Items require a title. The parser rejects unsupported types, malformed media
IDs, and invalid item data. Item order is preserved in the generated page.

For compatibility, the parser still accepts the original body format with
`## Short form`, `## Long form`, and optional `## Images`; it converts those
sections to the same subitem model. New authoring and the future GUI should use
`items`.

## Media registry

Every media file lives directly in `content/media/vv/` and is named with a
five-digit ID and extension: `00001.jpg`, `00002.mp3`, etc. IDs are permanent:
never rename an assigned file or reuse its number. The extension determines
the media subtype; allowed image types are JPG/JPEG, PNG, WebP, and GIF; audio
is MP3; documents are TXT, PDF, or HTML.

`content/media/manifest.json` has an `assets` array. Each entry contains:

```json
{
  "file": "00001.jpg",
  "type": "image",
  "title": "River at noon",
  "post": "river-day"
}
```

The manifest is the registry for the future GUI. The GUI should allocate the
next unused numeric ID, copy the imported asset into `vv/`, and add a matching
manifest record. The generator verifies uniqueness, file existence, item type,
and owning-post slug. IDs are restricted to `00001` through `20000`. It copies
only media referenced by published posts, so unreferenced source files do not
consume deployed file slots.

## Build contract

`python generator.py build`:

1. reads `config.toml`, all post records, and the media manifest;
2. validates every post, including drafts, and referenced media before
   replacing output;
3. rejects duplicate slugs and invalid or missing media references;
4. sorts published posts by descending date, then slug;
5. renders the newest published entry open and older entries closed;
6. copies referenced media to `build/vv/` and local CSS/JavaScript to `build/`; and
7. writes a reproducible `build/index.html`.

The same input files must produce the same output. Build errors must identify
the source post or asset and must not publish a partially rendered site.
The build counts all generated files and rejects output above `build.max_files`
in `config.toml` (20,000 by default).
`python generator.py clean` removes generated output.

## Generated HTML and visual structure

Every post uses the same structure:

```html
<article class="post" id="2026-12-16-river-day">
  <details class="post-entry">
    <summary>
      <time datetime="2026-12-16">12-16-26</time>
      <span class="post-title">A day by the river</span>
    </summary>
    <div class="post-body">
      <section class="subitem subitem--text">...</section>
      <section class="subitem subitem--gallery">...</section>
    </div>
  </details>
</article>
```

The display date uses `MM-DD-YY`; machine dates and anchors use the full ISO
date. Every subitem has the same section/title wrapper, with type-specific
content inside. Image galleries use compact thumbnails and an accessible
lightbox with previous/next navigation, Escape/backdrop close, and focus
restoration. `z.css` provides responsive layout, visible keyboard focus,
readable spacing, and constrained media. No analytics, cookies, remote fonts,
or remote assets are used. Native `<details>`, `<img>`, and `<audio>` behavior
must remain functional without JavaScript. Optional `site.email` and
`site.phone` configuration values add contact links to the header; omit them
to keep contact details private.

## GUI direction

The GUI should be an authoring layer over the post records and media registry,
not a second HTML generator. It should:

- create and edit post metadata and ordered typed subitems;
- import media into `content/media/vv/` and allocate IDs without reuse;
- update the media manifest with every imported asset;
- preview the same generated item structure and styles; and
- invoke the existing validation/build path before publication.

Posts remain grouped by date in the index. Separate generated long-form pages
can be considered later if actual content volume requires them; use stable
ISO-date paths rather than two-digit-year filenames. Keep the deployed file
count comfortably below the account's limit, including generated pages,
stylesheets, and other static files.

## Testing

The standard-library `unittest` suite verifies parsing and validation,
HTML escaping, media manifest checks, ordered item rendering, media copying,
newest-post disclosure state, and reproducible builds. The project requires
Python 3.12+, Jinja2, Markdown, and PyYAML.
