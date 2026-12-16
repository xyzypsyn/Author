# Static Site Generator Specification

## 1. Project purpose

Build a local-first Python program that turns dated plain-text posts and local media into a static website.

The first version will generate one page, `index.html`, with:

- dated posts in descending chronological order;
- one `<details>` element per post;
- stable date-based anchors;
- short and long text sections;
- local images displayed in an image row;
- a JavaScript lightbox for enlarged images;
- local MP3 files with native HTML audio controls;
- privacy-enhanced YouTube embeds; and
- a locally hosted stylesheet and script with no analytics or cookies.

The primary authored format is `.txt` with YAML front matter.

## 2. Project structure

```text
static-site-generator/
  spec/
  src/
  content/
    posts/
      2026-12-16-example.txt
    media/
      images/
      audio/
  templates/
  static/
  tests/
  build/
  generator.py
  config.toml
  pyproject.toml
  README.md
  SPECIFICATION.md
```

Directory conventions:

- `content/posts/` contains source documents.
- `content/media/images/` contains source images.
- `content/media/audio/` contains source MP3 files.
- `templates/` contains the HTML structure as a Python string template or Jinja template.
- `static/` contains source-controlled CSS and JavaScript.
- `build/` is the generated output and may be deleted safely.
- `src/` contains implementation modules.
- `tests/` contains parser, renderer, and integration tests.

Only `build/` should be deployed to Cloudflare Pages.

## 3. Source post format

Every post is a UTF-8 `.txt` file. YAML front matter starts on the first line with `---` and ends with another `---`.

Example:

```text
---
title: "A day by the river"
date: 2026-12-16
slug: river-2026-12-16
status: published
summary: "A short description for the page."
---

## Short form

The first paragraph is concise.

## Long form

The full account continues here.

## Images

![River at noon](images/river-noon.jpg)
![Bridge over the river](images/river-bridge.jpg)

## Audio

[[audio:morning-recording.mp3]]

## Video

https://www.youtube.com/watch?v=dQw4w9WgXcQ
```

### Required front-matter fields

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `title` | string | Yes | Human-readable post title |
| `date` | ISO date | Yes | Post date in `YYYY-MM-DD` format |
| `slug` | string | Yes | Stable URL-safe anchor suffix |
| `status` | string | No | `published` or `draft`; default is `draft` |
| `summary` | string | No | Short description or fallback for metadata |

For the first implementation:

- invalid required fields stop the build and print the source filename;
- duplicate slugs stop the build;
- only `published` posts appear in output;
- `slug` may contain lowercase ASCII letters, digits, and hyphens;
- the program never executes embedded HTML or JavaScript in source text.

## 4. Body conventions

The body is CommonMark-style plain text:

- blank lines separate paragraphs;
- `#`, `##`, and `###` create headings;
- `*text*` or `_text_` create emphasis;
- `**text**` or `__text__` create strong text;
- `[text](URL)` creates a link;
- `![alt](images/file.jpg)` creates an image;
- `[[audio:file.mp3]]` creates an audio player;
- a YouTube URL on its own line creates a privacy-enhanced embed;
- ordinary HTML is not accepted.

Phase one will recognize only these constructs:

- paragraphs;
- headings;
- emphasis;
- strong emphasis;
- ordinary links;
- images;
- audio directives;
- YouTube directives;
- unordered lists.

## 5. Internal post model

The parser should produce a typed post object rather than raw dictionaries where practical.

Conceptual fields:

```python
Post(
    title: str,
    date: date,
    slug: str,
    status: str,
    summary: str,
    short_form: str,
    long_form: str,
    images: list[MediaReference],
    audio: list[MediaReference],
    videos: list[YouTubeReference],
)
```

The parser separates `## Short form`, `## Long form`, `## Images`, `## Audio`, and `## Video` sections by exact heading names. A heading that does not match a recognized section will remain normal body content unless it is used as a heading under a recognized section.

For the first implementation, media may be discovered from directives anywhere in the body and copied to `build/media/<kind>/`.

## 6. Configuration

`config.toml` defines stable project settings:

```toml
[site]
title = "The Journal"
language = "en"
timezone = "UTC"

[paths]
posts = "content/posts"
images = "content/media/images"
audio = "content/media/audio"
templates = "templates"
static = "static"
output = "build"

[build]
clean_output = true

[videos]
privacy_domain = "www.youtube-nocookie.com"
```

Configuration keys should be read once and passed into parser, renderer, and build modules rather than read repeatedly by independent modules.

## 7. Build behavior

The CLI will be:

```text
python generator.py build
python generator.py serve
python generator.py check
python generator.py clean
python generator.py deploy
```

Phase one minimum:

```text
python generator.py build
python generator.py serve
```

Build behavior:

1. read `config.toml`;
2. discover `*.txt` files under `content/posts/`;
3. parse and validate front matter and body;
4. sort published posts by date descending, with slug as a tie-breaker;
5. remove `build/` if `clean_output` is true;
6. copy static CSS and JavaScript;
7. copy referenced images and MP3 files;
8. render `index.html`; and
9. print counts of published posts, skipped drafts, copied files, and warnings.

Build must be reproducible: the same inputs must produce the same HTML and file layout.

Build must fail atomically enough for authoring:

- do not leave a half-created `build/` for a failed source validation;
- validate every post and every media reference before replacing output;
- use a temporary directory, then replace `build/`.

## 8. HTML structure

All posts should be in a main element with one post section per date:

```html
<article class="post" id="2026-12-16-river-2026-12-16">
  <details class="post-entry">
    <summary>
      <time datetime="2026-12-16">16 December 2026</time>
      <span class="post-title">A day by the river</span>
    </summary>
    <div class="post-body">
      <!-- short, long, media, and video sections -->
    </div>
  </details>
</article>
```

The `<article>` ID is anchored at the date and slug:

```text
{YYYY-MM-DD}-{slug}
```

The anchor should never contain spaces or unsafe characters.

Only the newest published post is initially open. This requires rendering `<details open>` for the first post and omitting `open` on older posts.

If JavaScript is unavailable:

- `<details>` remains usable;
- images remain visible;
- MP3 audio remains usable;
- YouTube embeds remain a privacy-enhanced iframe; and
- no essential behavior requires JavaScript.

## 9. CSS conventions

`z.css` is the first stylesheet name and contains no external imports.

Class names use a small stable vocabulary:

- `.post-list`
- `.post`
- `.post-entry`
- `.post-body`
- `.short-form`
- `.long-form`
- `.img-row`
- `.img-row-item`
- `.audio-row`
- `.video-row`

CSS requirements:

- readable default typography;
- responsive image rows;
- keyboard-visible focus states;
- reduced-motion support;
- native `details` disclosure styling;
- MP3 and YouTube content constrained to the available width;
- no third-party fonts or remote assets.

The output may include one inline style block and one external stylesheet, but the first implementation should use only `build/z.css`.

## 10. JavaScript lightbox

The JavaScript file will be `z.js`.

It will:

- find `.img-row-item img`;
- open an accessible dialog or a semantically equivalent modal on image activation;
- show the selected image at a larger size;
- close with the close button, Escape key, and backdrop click;
- keep keyboard focus inside the lightbox while open;
- restore focus to the activated image after close;
- add `aria-haspopup="dialog"` and `aria-label` to activating image elements;
- never load a remote image in the lightbox.

If `dialog` is unsupported, the page will not require a custom JavaScript fallback in phase one.

## 11. Media handling

Images:

- accepted extensions: `.jpg`, `.jpeg`, `.png`, `.webp`, `.gif`;
- source location: `content/media/images/`;
- output location: `build/media/images/`;
- referenced images are validated before build;
- image dimensions are not altered in phase one;
- missing files stop the build.

MP3 audio:

- accepted extension: `.mp3`;
- source location: `content/media/audio/`;
- output location: `build/media/audio/`;
- reference missing files stop the build;
- browser playback uses `<audio controls preload="metadata">`.

YouTube:

- supported input forms:
  - `https://youtu.be/VIDEO_ID`
  - `https://www.youtube.com/watch?v=VIDEO_ID`
  - `https://youtube.com/watch?v=VIDEO_ID`
- the output URL is always `https://www.youtube-nocookie.com/embed/VIDEO_ID`;
- add `loading="lazy"`;
- add a descriptive title;
- add `referrerpolicy="strict-origin-when-cross-origin"`;
- no YouTube JavaScript or cookie-setting scripts are copied into the site.

## 12. Long text and short text

Phase one:

- `## Short form` is a required section;
- `## Long form` is a required section;
- no source post may omit either heading;
- each section may contain paragraphs and basic inline formatting;
- `short-form` content appears before `long-form` content.

Later phases may add post-level back-links or multiple dated entries after a long-form article.

## 13. Apple Notes and LibreOffice import

Direct integration is phase two.

Apple Notes:

- first release will import Apple Notes exported or copied as plain text;
- the program will not read the Notes database directly;
- if Apple export produces rich text, conversion should happen before source generation;
- image and audio attachments must be placed manually in the media directories.

LibreOffice Writer:

- first release will import `.odt` through an optional converter;
- `.odt` support requires a small conversion module;
- conversion output is reviewed before publication;
- original `.odt` files are retained as source inputs if desired;
- `.docx` is deferred until `.odt` support is stable.

No external conversion should happen silently in a production build: add `python generator.py import` later, with explicit source and destination arguments.

## 14. Git and deployment

Git conventions:

- commit source posts and source media;
- commit templates, CSS, JavaScript, and Python code;
- optionally commit `build/`;
- if `build/` is committed, rebuilding must make the working tree exactly match generated output;
- `build/` is excluded by `.gitignore` for a local-only workflow;
- Cloudflare Pages should deploy `build/`.

Cloudflare deployment:

- use Wrangler only after local build and verification;
- deployment command: `npx wrangler pages deploy build --project-name <project-name>`;
- a project name and account authentication are needed;
- no payment method should be required for ordinary static Pages use, but the user must verify account constraints in the live Cloudflare account;
- do not store Cloudflare tokens in source or Git.

The first deployment documentation will describe:

1. installing Node and Wrangler;
2. authenticating Wrangler;
3. creating or selecting a Pages project;
4. building locally;
5. deploying `build/`; and
6. updating by rebuilding and redeploying.

## 15. Testing

The test suite should prove behavior, not implementation details.

Required tests:

- parse valid front matter;
- reject missing title, date, or slug;
- reject invalid slug and date formats;
- reject duplicate slugs;
- sort posts by date descending;
- keep draft posts out of output;
- render an open `<details>` for the newest post;
- render images in `.img-row`;
- render MP3 controls;
- convert YouTube watch URLs and short URLs to no-cookie embed URLs;
- reject missing image and audio references;
- escape source text;
- prevent ordinary HTML injection;
- produce identical output on repeated clean builds;
- copy only referenced media.

Phase-one test tools:

- standard-library `unittest`;
- no browser test framework dependency.

## 16. Dependencies

Preferred first implementation:

- Python 3.12 or newer;
- standard library for YAML? `PyYAML` may be used for front matter;
- `Jinja2` for HTML templates;
- `Markdown` for the body;
- no JavaScript build tool.

Dependency policy:

- pin direct dependencies in `pyproject.toml`;
- do not add optional importers in the first implementation;
- use a virtual environment;
- lock dependencies when package tooling is selected.

Before implementation, add one small dependency review and document why it is needed.

## 17. Implementation phases

### Phase 1: text-only specification proof

- create project directories;
- implement front-matter parsing;
- implement post validation;
- implement HTML rendering;
- add `z.css`;
- render published posts inside `<details>`;
- add tests for parsing and sorting.

### Phase 2: local media

- image copying and image rows;
- MP3 copying and players;
- YouTube no-cookie conversion;
- lightbox JavaScript;
- build atomicity.

### Phase 3: local serving and authoring

- `serve` command;
- rebuild after source changes;
- clear build/serve status messages;
- importer for Apple-exported text;
- importer for LibreOffice `.odt`.

### Phase 4: deployment support

- deployment instructions;
- `deploy` command;
- Git release workflow;
- Cloudflare Pages project documentation.

## 18. Acceptance criteria

The initial implementation is complete when:

1. `python generator.py build` succeeds from a fresh checkout;
2. the output contains `build/index.html`;
3. `build/z.css` and `build/z.js` exist;
4. published `.txt` posts appear newest first;
5. each post uses a stable date-and-slug ID;
6. newest post starts open;
7. missing required fields stop the build with a useful filename;
8. a referenced image or MP3 missing on disk stops the build;
9. YouTube input becomes a no-cookie embed;
10. repeated builds create byte-identifiable equivalent output;
11. all tests pass; and
12. generated output opens directly in a browser.
