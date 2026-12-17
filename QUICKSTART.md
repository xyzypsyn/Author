# Author Quickstart

Author is a local browser app for writing posts and building your site. It does
not sign in to GitHub or push files. If configured, it can deploy to Cloudflare
Pages through Wrangler after a separate confirmation. Python 3.12 or newer is
required; `python3` may point to 3.12, 3.14, or another supported version.

## Fastest: run from this checkout

In Ubuntu Terminal, change to the project directory and install once:

```bash
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

Start Author:

```bash
.venv/bin/author
```

It opens at <http://127.0.0.1:8765/>. Keep the terminal open while using it;
press **Ctrl+C** there to stop the app. If this checkout is also connected to
GitHub, posts saved in it are local until you explicitly push. For a blog that
must stay outside the GitHub repository, use the separate-project setup below.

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

Create a separate, initially empty site folder and copy the project files it
needs. This copies the current posts and media too, but **not** the Git
repository or its history:

```bash
mkdir -p "$HOME/blogs/f21p"
cp -a config.toml content templates static authoring_static "$HOME/blogs/f21p/"
```

Run Author against that site folder:

```bash
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p"
```

Your posts, media, revisions, and generated `build/` now live under
`~/blogs/f21p`, which has no `.git` directory. Update the program checkout with
`git -C "$HOME/apps/f21-author" pull --ff-only`; this does not upload your
blog. Site templates and static assets are stored in the site folder, so
changes to those assets need to be copied there deliberately when you choose
to adopt them.

## Write and build

In Author, create a post, add text or media, and save it. Saving writes the post,
builds the published site, and refreshes the local preview, which includes
drafts. Use **Browse existing posts** for the in-browser post overview, search,
preview, and editing. Leave **Status** as **Draft** while composing; drafts
appear only in the local preview. Set a post to **Published** when it should
appear on the public site.

Build from the program checkout for the separate site:

```bash
"$HOME/apps/f21-author/.venv/bin/author" --project-dir "$HOME/blogs/f21p" build
```

The generated site is in `~/blogs/f21p/build/`. Set a different build
destination in the site's `config.toml` under `[paths].output`. Author never
deploys just because you saved or previewed.

To add the explicit Cloudflare Pages button, configure the site project's
`config.toml` with your Pages project name and production branch, then install
and authenticate Wrangler. After saving a post, review the local preview and
click **Deploy to Cloudflare Pages**. Author rebuilds the published output and
asks for confirmation before deploying. Drafts are excluded. The CLI equivalent
is `author --project-dir "$HOME/blogs/f21p" deploy`. Full Wrangler setup details
are in [USER_GUIDE.md](USER_GUIDE.md).
