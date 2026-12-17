# Author Quickstart

Author is a local browser app for writing posts and building your site. It does
not sign in to GitHub or push files. If configured, it can deploy to Cloudflare
Pages through Wrangler after a separate confirmation. Python 3.12 or newer is
required; `python3` may point to 3.12, 3.14, or another supported version.

## Install and start

In Ubuntu Terminal, change to the project directory and install once:

```bash
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

With the virtual environment active, type `author` for the terminal menu.
Without activating it, call the command by its path:

```bash
.venv/bin/author
```

The menu is the default. Choose **Open browser editor**, or launch the browser
directly with `.venv/bin/author --gui` (short form: `-g`). Keep the terminal
open while using the browser; press **Ctrl+C** there to stop it. A browser
window opens at <http://127.0.0.1:8765/>.

To type `author` from any directory without activating `.venv`, install the
checkout as a user command with pipx:

```bash
sudo apt install pipx
pipx ensurepath
pipx install --editable "$HOME/apps/f21-author"
```

Open a new terminal if requested by `pipx ensurepath`. The editable install
uses the program checkout, so `git pull` updates its code.

## Separate blog files from the GitHub checkout

This is the recommended setup if you want to update the program without putting
your blog files in its Git repository. The example uses
`~/apps/f21-author` for the program and `~/blogs/f21p` for the site. Substitute
your own paths if you prefer.

Clone and install the program if you have not already:

```bash
mkdir -p "$HOME/apps"
git clone https://github.com/xyzypsyn/static-site-generator.git "$HOME/apps/f21-author"
cd "$HOME/apps/f21-author"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

Create a separate site folder. Point Author at a new or empty directory and it
initializes the starter structure there; it does not copy the program
repository or its posts:

```bash
mkdir -p "$HOME/blogs/f21p"
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p"
```

For an existing Author project, the same command opens it. On later launches,
`author` remembers the last selected project. You can also run:

```bash
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p"
```

Your posts, media, revisions, and generated `build/` now live under
`~/blogs/f21p`, which has no `.git` directory. Update the program checkout with
`git -C "$HOME/apps/f21-author" pull --ff-only`; this does not upload your
blog. The starter site has its own templates and static assets in this folder.

## Write and build

In Author, create a post, add text or media, and save it. Saving writes the
post, builds the published site, and refreshes the local preview, which
includes drafts. Use **Browse existing posts** for the in-browser post
overview, search, preview, and editing. Leave **Status** as **Draft** while
composing; drafts appear only in the local preview. Set a post to **Published**
when it should appear on the public site.

Build from the program checkout for the separate site:

```bash
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p" build
```

The generated site is in `~/blogs/f21p/build/`. Set a different build
destination in the site's `config.toml` under `[paths].output`. Author never
deploys just because you saved or previewed.

To view the deployable site in its own browser window, click **Build and open
published site** in Author. It rebuilds the configured output and serves it
with a loopback-only Python HTTP server. To view drafts in a separate window,
use **Build and open draft preview**; drafts remain out of the deployable
output.
Use **Build published site** to rebuild without opening another window.

Open **Settings** in the browser to choose the build output directory and,
optionally, enable Cloudflare Pages deployment. The settings page can load
available projects from Wrangler and save the selected project and production
branch. After saving a post, review the preview and click **Deploy to
Cloudflare Pages**; Author confirms, rebuilds, and deploys. Drafts are excluded.
The CLI equivalent is `author --project-dir "$HOME/blogs/f21p" deploy`.
Wrangler installation and login details are in [USER_GUIDE.md](USER_GUIDE.md).
