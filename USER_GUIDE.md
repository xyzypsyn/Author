# Author User Guide

This guide explains how to install Author, keep a personal site outside the
program's GitHub repository, write and edit posts, build the site, and update
the program. For the shortest setup, see [QUICKSTART.md](QUICKSTART.md).

## What runs where

Author is a Python command-line program with a browser interface served only
on your own computer. It does not need a GitHub login and does not upload,
commit, or deploy anything. It writes posts, media, revision snapshots, and
build output only in the selected site project.

For a blog that should not be pushed to the program repository, keep two
directories:

| Directory | Purpose | GitHub connection |
| --- | --- | --- |
| `~/apps/f21-author` | Program source, virtual environment, and updates | Git clone; use `git pull` to update |
| `~/blogs/f21p` | Blog config, posts, media, templates, and `build/` | No `.git` directory or GitHub remote |

Because the blog project has no `.git`, Git commands in the program directory
cannot include its files in a push. A GitHub login on the computer does not
cause Author to use that login.

## Install the program

Python 3.12 or newer is required. On Ubuntu, `python3` may be a newer version,
such as 3.14; check it with `python3 --version`.

Clone the repository and create its virtual environment:

```bash
mkdir -p "$HOME/apps"
git clone https://github.com/xyzypsyn/static-site-generator.git "$HOME/apps/f21-author"
cd "$HOME/apps/f21-author"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

The editable install makes the `author` command use the code in this checkout.
If you already cloned the repository, use its existing directory instead of
cloning again. If Python 3.12 is not installed but `python3 --version` reports
3.12 or newer, use `python3` in the virtual-environment command.

## Create the separate blog project

Author needs a project folder containing `config.toml`, post and media
directories, the media manifest, site templates and static files, and
Author's browser assets. The repository clone already has these files. Copy
them into a new, empty site directory; do not copy `.git` or `.venv`:

```bash
mkdir -p "$HOME/blogs/f21p"
cp -a config.toml content templates static authoring_static "$HOME/blogs/f21p/"
```

The `content` copy includes the posts and media present in the repository at
the time of copying. The blog folder is separate local data, not a second Git
clone. Author can also use any existing compatible project folder by passing
its path with `--project-dir`.

Start the browser app:

```bash
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p"
```

It opens <http://127.0.0.1:8765/> and listens only on the local computer. Keep
the terminal running while you use the app; press **Ctrl+C** in that terminal
to stop it. To use another port, add `--port 8766`.

## Create and edit posts

1. Add an optional title. Author suggests a slug from the title, or a
   date-and-time slug when the title is blank. Slugs must be unique and use
   lowercase letters, digits, and hyphens.
2. Set the date and time. Author stores it in UTC.
3. Keep the status as **Draft** while composing.
4. Add and order text, image gallery, audio, document, or YouTube items.
5. Save the post and use the local preview to review it.

Use **Browse existing posts** to search, preview, or edit saved posts. Editing
preserves the slug and existing media IDs. Author keeps recoverable post and
manifest snapshots in `.author-history/`; the Revision history page can restore
a saved version. Restoring a revision does not restore deleted media files.

Text supports Markdown and sanitized formatted clipboard content. For galleries,
add descriptive alt text for accessibility. Audio must be MP3. TXT and HTML
documents are rendered as post content; PDFs are linked. YouTube items use the
privacy-enhanced `youtube-nocookie.com` embed, but still contact YouTube during
playback. Unlisted videos can be watched by anyone with the link.

Supported images are JPEG, PNG, WebP, GIF, BMP, TIFF, HEIC/HEIF, and AVIF.
BMP, TIFF, HEIC/HEIF, and AVIF are converted to WebP; multi-frame images in
formats being converted are rejected. Each uploaded or deployed file is
limited to 26,214,400 bytes (25 MiB). Author assigns media filenames and IDs.

The Media audit page and `author media-audit` report missing, unregistered,
unreferenced, or misowned media. The audit is non-destructive; it does not
delete local media.

## Use Author from the terminal

Run commands from the program checkout. Pass the blog path explicitly:

```bash
cd "$HOME/apps/f21-author"
.venv/bin/author --project-dir "$HOME/blogs/f21p" list
.venv/bin/author --project-dir "$HOME/blogs/f21p" build
.venv/bin/author --project-dir "$HOME/blogs/f21p" media-audit
```

For structured editing, export a post to YAML, edit it, then import the
changes:

```bash
.venv/bin/author --project-dir "$HOME/blogs/f21p" export my-post --output my-post.yaml
.venv/bin/author --project-dir "$HOME/blogs/f21p" edit my-post --file my-post.yaml
```

Keep the exported `_revision` field in the YAML. Author uses it to reject
stale edits. Existing media should remain `file` references; use `path` for
new files to import. See `.venv/bin/author --help` and
`.venv/bin/author edit --help` for command options.

## Build and deploy

Build the site with:

```bash
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p" build
```

The output is `$HOME/blogs/f21p/build/`. Drafts are excluded. The build
validates posts and media before replacing output, so a failed build leaves an
existing `build/` unchanged. The generator does not deploy to Cloudflare and
does not provide a Wrangler upload button. Deploy only the generated `build/`
directory using your Cloudflare Pages deployment method.

### Easiest: upload the build in Cloudflare's dashboard

Use a Pages **Direct Upload** project, not a Git-integrated project. In the
Cloudflare dashboard, create a Pages project using Direct Upload, then upload
the `build/` folder from your blog project. Direct Upload sends the generated
site, not your posts, media originals, or program source. The dashboard also
accepts a ZIP of the build output. See Cloudflare's
[Direct Upload guide](https://developers.cloudflare.com/pages/get-started/direct-upload/).

### Command line: deploy with Wrangler

This method requires Node.js and npm. Wrangler logs in to Cloudflare; that is
separate from your GitHub (`gh`) login. From any terminal:

```bash
npx wrangler login
npx wrangler pages project create f21p
npx wrangler pages deploy "$HOME/blogs/f21p/build" --project-name f21p
```

The project-create command asks for the production branch. Use the same Pages
project name for future deployments. The deploy command uploads only the
`build/` directory. See Cloudflare's
[Wrangler Direct Upload instructions](https://developers.cloudflare.com/pages/get-started/direct-upload/)
and [Pages limits](https://developers.cloudflare.com/pages/platform/limits/).
The Free plan permits 20,000 files per site and each file is limited to 25 MiB;
Author enforces those same limits by default.

For a local check of the built output, open another terminal and run:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$HOME/blogs/f21p/build"
```

Visit <http://127.0.0.1:8000/> and stop the server with **Ctrl+C**.

## Update and back up

To update the program, fetch the newest repository version:

```bash
git -C "$HOME/apps/f21-author" pull --ff-only
```

This fetches and applies upstream program changes. It does not push, and it
does not alter the separate blog directory. If the update changes dependencies,
refresh the environment from the program checkout:

```bash
cd "$HOME/apps/f21-author"
.venv/bin/python -m pip install -e .
```

Templates and static assets are stored in the blog project and are not
automatically replaced by a program update. Review and copy any updated
`templates/`, `static/`, or `authoring_static/` files deliberately, taking care
not to overwrite custom site changes. Back up the entire blog directory,
especially `content/`, `.author-history/`, and `config.toml`; the program
checkout is not a backup of later blog edits.

## Common setup issues

- **`python3.12: command not found`:** use `python3` if `python3 --version`
  reports 3.12 or newer.
- **`author: command not found`:** run the installed command by its full path,
  such as `.venv/bin/author`, from the program checkout.
- **Project is not compatible:** make sure the selected folder has
  `config.toml`, `content/posts/`, the media manifest and directory,
  `templates/`, `static/`, and `authoring_static/`.
- **Browser does not open:** enter `http://127.0.0.1:8765/` manually while the
  Author process is running.
- **Port is in use:** start Author with another port, for example
  `.venv/bin/author --port 8766`.
