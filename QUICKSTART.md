# A-U-T-H-O-R Quickstart

**A-U-T-H-O-R** stands for **Automated Upload Tool for HTML & Organized
Resources**. It is the browser-based authoring app for creating posts and
importing media into this project; that is its public-facing application name.
The CLI subcommand used to start it is `author`; it is not a separate installed
desktop application.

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
.venv/bin/python generator.py author
```

The app opens at <http://127.0.0.1:8765/> and listens only on this computer.
Keep the terminal open while using it; press **Ctrl+C** in that terminal to
stop the app. If port 8765 is already in use, choose another, for example:

```bash
.venv/bin/python generator.py author --port 8766
```

## 3. Create a post

1. Enter an optional **Post title**. The app suggests a slug from the title;
   otherwise it suggests one from the date and time. You can edit the slug.
   It must be unique and use lowercase letters, digits, and hyphens.
2. Set the **Date and time** in your local time. The app stores it as UTC with
   seconds.
3. Optionally add a summary. Leave **Status** as **Draft** while composing.
4. Use **Add text**, **Add image gallery**, **Add audio**, or **Add document**
   to add ordered content items. Add multiple items as needed. Use **Move up**
   and **Move down** to reorder them; item titles are optional.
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
6. Select **Save post and build preview**. The post and media are saved in the
   project, and the site is rebuilt. The preview appears below the form and can
   also be opened in a new tab.

The app creates new posts; it does not edit existing ones. To change a post
after saving, edit its source under `content/posts/`.

## 4. Preview and publish

Drafts are saved but excluded from the generated site preview. To see the new
entry in that preview, set its status to **Published** before saving. This
changes the local post record and build only; it does **not** deploy the site.
The app does not currently provide a Wrangler deployment button.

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
being converted are rejected. Each uploaded file must be at most 24,000,000
bytes (24 MB), and the build enforces the same maximum for every deployed file.
Media filenames and IDs are assigned automatically.

## What is not included

The app runs from this project checkout; there is no Ubuntu package or
application-menu launcher yet. Deployment to Cloudflare Pages is a separate
step and requires Wrangler configuration.
