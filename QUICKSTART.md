# Author Quickstart

**Author** is the browser-based app for creating posts and importing media into
this project. Its command-line command is `author`; it is not yet a separately
installed desktop application.

## 1. Set up once

Open a terminal in the project directory. Python 3.12 or newer is required.
Create the virtual environment and install the project dependencies:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

Skip this step if `.venv` is already set up.

## 2. Start the app

From the project directory, run:

```bash
.venv/bin/author
```

The app opens at <http://127.0.0.1:8765/> and listens only on this computer.
Keep the terminal open while using it; press **Ctrl+C** in that terminal to
stop the app. If port 8765 is already in use, choose another, for example:

```bash
.venv/bin/author --port 8766
```

Author uses the current compatible project when launched from its directory.
Otherwise, it reopens the most recently used project or asks for a compatible
project path. To choose another project at any time, run `author --setup`.
Author remembers recent project paths in
`$XDG_CONFIG_HOME/author/state.json` (normally `~/.config/author/state.json`);
it does not store post content there.

You can also select a compatible project checkout directly. It must have
project configuration, posts and media directories, a manifest, site
templates/static files, and Author's templates/assets. Arbitrary content
folders or creating a new project from scratch are not supported yet.

```bash
.venv/bin/author --project-dir /path/to/project
```

## 3. Create a post

1. Enter an optional **Post title**. The app suggests a slug from the title;
   otherwise it suggests one from the date and time. You can edit the slug.
   It must be unique and use lowercase letters, digits, and hyphens.
2. Set the **Date and time** in your local time. The app stores it as UTC with
   seconds.
3. Optionally add a summary. Leave **Status** as **Draft** while composing.
4. Use **Add text**, **Add image gallery**, **Add audio**, **Add document**, or
   **Add YouTube video** to add ordered content items. Add multiple items as
   needed. Use **Move up** and **Move down** to reorder them; item titles are
   optional.
5. Add content to each item:
   - **Text:** type or paste formatted content. The toolbar supports bold,
     italic, underline, and code blocks. Clipboard HTML is sanitized; plain
     text `[code]...[/code]` blocks are retained as code.
   - **Image gallery:** select one or more images in the file picker. You can
     add another gallery item for a separate set. Alt text is optional in the
     form, but descriptive alt text is recommended for accessibility.
   - **Audio:** select an MP3 file.
   - **Document:** select a TXT, PDF, or HTML file. TXT and HTML are rendered
     as post content; PDFs appear as links.
   - **YouTube video:** paste a YouTube share URL or video ID. Set the video's
     visibility to **Unlisted** and allow embedding in YouTube Studio first;
     Author does not upload videos or change YouTube settings.
6. Select **Save post and build preview**. The post and media are saved in the
   project, and the site is rebuilt. The preview appears below the form and can
   also be opened in a new tab.

Choose **Browse existing posts** to search prior posts by title, slug, or
summary and filter by published/draft status. Select a result to open it in the
local preview, or choose **Edit post** to open it in the Author form. Saving an
edit preserves the slug and existing media IDs and stores a recoverable post
and manifest snapshot in `.author-history/`.

The CLI can also export and edit the same structured post data:

```bash
.venv/bin/author list
.venv/bin/author export my-post --output my-post.yaml
# Edit the YAML, then:
.venv/bin/author edit my-post --file my-post.yaml
.venv/bin/author history my-post
.venv/bin/author restore my-post REVISION_ID --yes
.venv/bin/author media-audit
```

In YAML records, keep existing media as `file` references; use `path` values
for newly imported files. Relative paths are resolved from the YAML file's
directory. Preserve the exported `_revision` field; stale edits are rejected.
The **Media audit** page or `author media-audit` reports issues without
deleting assets.

## 4. Preview and publish

Drafts appear in the Author preview with a clear draft label, but are excluded
from `build/`, the deployable site output. The separate server below serves
only `build/`. Changing a post to **Published** affects the local build only;
it does **not** deploy the site. Author does not currently provide a Wrangler
deployment button.

To serve the generated `build/` directory separately, open another terminal
in the project directory and run:

```bash
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory build
```

Then visit <http://127.0.0.1:8000/>. Stop this server with **Ctrl+C** in its
terminal.

## Media limits and formats

JPEG, PNG, WebP, and GIF images are kept in their original format. BMP, TIFF,
HEIC/HEIF, and AVIF images are converted to WebP; multi-frame images in formats
being converted are rejected. Each uploaded file must be at most 26,214,400
bytes (25 MiB), and the build enforces the same maximum for every deployed file.
Media filenames and IDs are assigned automatically.

YouTube items use the `youtube-nocookie.com` privacy-enhanced embed domain.
This reduces cookie use before playback, but does not prevent third-party
requests to YouTube or guarantee that playback uses no cookies. An unlisted
video is not private: anyone with its link can watch and share it.

## What is not included

The app runs from this project checkout; there is no Ubuntu package or
application-menu launcher yet. Deployment to Cloudflare Pages is a separate
step and requires Wrangler configuration.
