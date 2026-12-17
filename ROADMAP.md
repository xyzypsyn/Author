# Author Roadmap

## Product direction

Author is a local-first tool for authoring a static site: writing and arranging
posts, importing media, previewing the result, and eventually publishing it.
The browser app is an interface to a site project, not the place where the
project's only copy of its content lives.

The deployment boundary stays explicit:

- `build/` contains published content and is the only directory deployed.
- `.author-preview/` is a local preview that can include drafts.
- YouTube videos are embedded from YouTube; uploads and visibility settings
  remain in the account owner's control.
- The per-file deployment limit remains 24,000,000 bytes.

## Current working model

Author can create posts with optional titles, UTC timestamps, ordered text,
gallery, MP3, document, and YouTube items. It imports supported images,
preserves media IDs through the manifest, sanitizes pasted HTML, builds the
published site, and provides a separate draft-inclusive preview. The `author`
command launches it from an Author-compatible checkout.

The current working tree now provides persistent recent-project selection
through the CLI and a searchable browser post library. It does not yet create
new project folders, edit existing posts in the GUI, include a desktop
launcher, or provide a Wrangler deployment flow.

## Priority 1: Project setup and persistence

Complete project setup and make the folder choice reusable before packaging:

1. Add a first-run option to create a new site project as well as open an
   existing compatible one. Validate before writing.
2. Keep the recent-project selector re-accessible from the browser app, not
   only `author --setup`.
3. Keep site configuration in the project's `config.toml`; keep app-level
   preferences separately under the user's XDG configuration directory.
   The current working tree uses a versioned `state.json` for recent paths.

The term for settings that survive closing and reopening the app is
**persistent settings** or **persisted state**. A database is not needed for
this. Posts and media already have suitable durable sources of truth:
structured post files, media files, and `content/media/manifest.json`.

## Priority 2: Finish the post library and editing

The first browser post-library page is implemented: it lists, searches, filters,
and previews existing posts. Extend this multi-page interface with:

- **Projects:** select, open, create, and switch the current site.
- **Posts:** retain browsing/search/filtering and add safe edit actions.
- **New/edit post:** open an existing post, revise it, reorder items, and save
  without changing its slug or accidentally reusing media IDs.
- **Media:** review files and their manifest ownership.
- **Settings/help:** explain site configuration, preview, and deployment.

Editing must preserve the text-file source of truth and update post files and
the media manifest safely. Add confirmation and recovery before offering
permanent deletion. Keep each page keyboard-usable and avoid requiring a
single-page-app framework.

## Priority 3: Safe authoring and preview

- Keep draft-inclusive preview separate from deployable `build/`; identify
  drafts clearly and make the distinction hard to miss.
- Preserve the current atomic save/build behavior; improve error messages and
  prevent losing unsaved form work when navigating away or switching projects.
- Add recoverable backups or revision history before implementing destructive
  edit/delete operations.
- Keep publishing explicit. Previewing or saving must never deploy to Pages.

## Priority 4: Verify the working model

- Test the GUI in a real supported browser with keyboard-only navigation and a
  screen reader; do not claim accessibility certification without that audit.
- Test YouTube playback with an actual unlisted video whose owner permits
  embedding. `youtube-nocookie.com` is privacy-enhanced mode, not a guarantee of
  zero third-party requests or cookies.
- Test real MP3 playback and image conversion inputs, including rejection of
  oversized and unsupported files.
- Exercise interrupted saves, invalid manifests, duplicate slugs, moved or
  missing project folders, and preview/build failures.

## Deferred: Ubuntu package

Defer the `.deb` until next month, targeting **amd64 Ubuntu 26.04.1 LTS** only.
Package the application and launcher, not a user's site content. The package
depends on Priority 1: it must open a writable project folder rather than
trying to write into system-installed application files. Test installation,
upgrade, removal, and a clean first launch on the target Ubuntu release.

The public app name and menu label are **Author**; the CLI command is `author`.
`generator.py` may remain an internal module. Renaming the GitHub repository
and package metadata is a separate naming/release decision.

## Later: Optional Pages deployment

After local authoring and preview are dependable, add an opt-in Wrangler flow:
show what will be deployed, build and validate first, then require an explicit
confirmation before uploading. Keep local-only authoring fully usable without
Cloudflare credentials.
