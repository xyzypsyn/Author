(() => {
  const form = document.querySelector("#post-form");
  const itemList = document.querySelector("#items");
  const statusMessage = document.querySelector("#status-message");
  const postTitle = document.querySelector("#post-title");
  const postSlug = document.querySelector("#post-slug");
  const postTime = document.querySelector("#post-time");
  let slugWasEdited = false;
  let nextItemId = 0;
  let nextInputId = 0;

  const itemLabels = {
    text: "Text",
    gallery: "Image gallery",
    audio: "Audio",
    document: "Document",
    youtube: "YouTube video",
  };
  const accepts = {
    gallery: ".jpg,.jpeg,.png,.webp,.gif,.bmp,.tif,.tiff,.heic,.heif,.avif",
    audio: ".mp3,audio/mpeg",
    document: ".txt,.pdf,.html",
  };

  function localDateTimeValue(value = new Date()) {
    const local = new Date(value.getTime() - value.getTimezoneOffset() * 60_000);
    return local.toISOString().slice(0, 19);
  }

  function timestampFromLocal(value) {
    return new Date(value).toISOString().replace(/\.\d{3}Z$/, "Z");
  }

  function updateUtcDisplay() {
    const output = document.querySelector("#utc-time");
    if (!postTime.value) {
      output.textContent = "";
      return;
    }
    const timestamp = timestampFromLocal(postTime.value);
    output.textContent = `Stored as ${timestamp} (UTC).`;
  }

  function slugify(value) {
    return value
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
  }

  function updateGeneratedSlug() {
    if (slugWasEdited) return;
    const fromTitle = slugify(postTitle.value);
    if (fromTitle) {
      postSlug.value = fromTitle;
      return;
    }
    if (postTime.value) {
      postSlug.value = `entry-${timestampFromLocal(postTime.value)
        .slice(0, 19)
        .replace(/[T:]/g, "-")}`;
    }
  }

  function makeButton(text, label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.setAttribute("aria-label", label);
    button.addEventListener("click", action);
    return button;
  }

  function makeTextControl(parent, labelText, id, type = "text") {
    const label = document.createElement("label");
    label.htmlFor = id;
    label.textContent = labelText;
    const input = document.createElement("input");
    input.id = id;
    input.type = type;
    parent.append(label, input);
    return input;
  }

  function cleanClipboardHTML(source) {
    const allowed = new Set([
      "A", "B", "BLOCKQUOTE", "BR", "CODE", "DD", "DL", "DT", "DIV",
      "EM", "FIGCAPTION", "FIGURE", "H1", "H2", "H3", "H4", "H5", "H6",
      "I", "LI", "MAIN", "NAV", "OL", "P", "PRE", "SECTION", "SPAN",
      "STRONG", "TABLE", "TBODY", "TD", "TH", "THEAD", "TR", "U", "UL",
    ]);
    const parsed = new DOMParser().parseFromString(source, "text/html");

    function copyNode(node) {
      if (node.nodeType === Node.TEXT_NODE) {
        return document.createTextNode(node.nodeValue || "");
      }
      if (!(node instanceof Element)) return document.createDocumentFragment();
      const tag = node.tagName.toUpperCase();
      if (["SCRIPT", "STYLE", "IFRAME", "OBJECT", "EMBED"].includes(tag)) {
        return document.createDocumentFragment();
      }
      const container = allowed.has(tag)
        ? document.createElement(tag.toLowerCase())
        : document.createDocumentFragment();
      if (tag === "A" && container instanceof HTMLAnchorElement) {
        const href = node.getAttribute("href") || "";
        let safe = false;
        try {
          const parsedUrl = new URL(href, window.location.href);
          safe =
            ["http:", "https:", "mailto:", "tel:"].includes(parsedUrl.protocol) &&
            !href.trim().startsWith("//") &&
            !href.trim().startsWith("\\");
        } catch {
          safe = false;
        }
        if (safe) container.setAttribute("href", href);
      }
      for (const child of node.childNodes) container.append(copyNode(child));
      return container;
    }

    const fragment = document.createDocumentFragment();
    for (const child of parsed.body.childNodes) fragment.append(copyNode(child));
    return fragment;
  }

  function escapeHTML(value) {
    return value
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function plainTextWithCodeBlocks(plain) {
    const pattern = /\[code(?:=[^\]]*)?\]([\s\S]*?)\[\/code\]/gi;
    let cursor = 0;
    let html = "";
    for (const match of plain.matchAll(pattern)) {
      const before = plain.slice(cursor, match.index);
      html += escapeHTML(before).replace(/\r\n?|\n/g, "<br>");
      html += `<pre><code>${escapeHTML(match[1])}</code></pre>`;
      cursor = match.index + match[0].length;
    }
    html += escapeHTML(plain.slice(cursor)).replace(/\r\n?|\n/g, "<br>");
    return html;
  }

  function insertAtSelection(editor, fragment) {
    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0) return;
    const range = selection.getRangeAt(0);
    if (!editor.contains(range.commonAncestorContainer)) return;
    range.deleteContents();
    const endMarker = document.createTextNode("");
    fragment.append(endMarker);
    range.insertNode(fragment);
    range.setStartAfter(endMarker);
    range.collapse(true);
    selection.removeAllRanges();
    selection.addRange(range);
  }

  function addTextEditor(parent, id) {
    const toolbar = document.createElement("div");
    toolbar.className = "editor-toolbar";
    toolbar.setAttribute("role", "group");
    toolbar.setAttribute("aria-label", "Text formatting");
    const editor = document.createElement("div");
    editor.id = `editor-${id}`;
    editor.className = "rich-editor";
    editor.contentEditable = "true";
    editor.setAttribute("role", "textbox");
    editor.setAttribute("aria-multiline", "true");
    editor.setAttribute("aria-label", "Text content; type or paste formatted text");

    for (const [command, label] of [
      ["bold", "Bold"],
      ["italic", "Italic"],
      ["underline", "Underline"],
      ["formatBlock", "Code block"],
    ]) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("mousedown", (event) => event.preventDefault());
      button.addEventListener("click", () => {
        editor.focus();
        document.execCommand(
          command,
          false,
          command === "formatBlock" ? "pre" : undefined,
        );
      });
      toolbar.append(button);
    }

    editor.addEventListener("paste", (event) => {
      const clipboard = event.clipboardData;
      if (!clipboard) return;
      event.preventDefault();
      const html = clipboard.getData("text/html");
      if (html) {
        insertAtSelection(editor, cleanClipboardHTML(html));
      } else {
        const plain = clipboard.getData("text/plain");
        const codePattern = /\[code(?:=[^\]]*)?\]([\s\S]*?)\[\/code\]/gi;
        if (codePattern.test(plain)) {
          insertAtSelection(
            editor,
            cleanClipboardHTML(plainTextWithCodeBlocks(plain)),
          );
        } else {
          document.execCommand("insertText", false, plain);
        }
      }
    });

    parent.append(toolbar, editor);
    return editor;
  }

  function refreshSelectedFiles(block, fileInput, altList, altValues = []) {
    altList.replaceChildren();
    Array.from(fileInput.files || []).forEach((file, index) => {
      const row = document.createElement("li");
      const filename = document.createElement("span");
      filename.textContent = file.name;
      row.append(filename);
      if (block.dataset.kind === "gallery") {
        const alt = document.createElement("input");
        alt.type = "text";
        alt.autocomplete = "off";
        alt.dataset.altIndex = String(index);
        alt.value = altValues[index] || "";
        alt.setAttribute("aria-label", `Alt text for ${file.name} (optional)`);
        const label = document.createElement("label");
        label.append("Alt text (optional) ", alt);
        row.append(label);
        row.append(
          makeButton("Remove image", `Remove ${file.name} from this upload`, () => {
            const files = Array.from(fileInput.files || []);
            const values = Array.from(
              altList.querySelectorAll("[data-alt-index]"),
              (input) => input.value,
            );
            files.splice(index, 1);
            values.splice(index, 1);
            const transfer = new DataTransfer();
            files.forEach((selectedFile) => transfer.items.add(selectedFile));
            fileInput.files = transfer.files;
            refreshSelectedFiles(block, fileInput, altList, values);
          }),
        );
      }
      altList.append(row);
    });
  }

  function addItem(kind, initialItem = null) {
    const id = nextItemId++;
    const row = document.createElement("li");
    const block = document.createElement("fieldset");
    block.className = "item-card";
    block.dataset.kind = kind;
    const legend = document.createElement("legend");
    legend.textContent = itemLabels[kind];
    block.append(legend);

    makeTextControl(block, "Item title (optional)", `item-title-${id}`);
    const title = block.querySelector(`#item-title-${id}`);
    title.dataset.role = "item-title";
    if (initialItem) title.value = initialItem.title || "";

    if (kind === "text") {
      const editor = addTextEditor(block, id);
      if (initialItem) editor.innerHTML = initialItem.editor_html || "";
    } else if (kind === "youtube") {
      const videoUrl = makeTextControl(
        block,
        "YouTube video URL or ID",
        `item-youtube-${id}`,
      );
      videoUrl.dataset.role = "youtube-url";
      videoUrl.placeholder = "Paste the share link or 11-character video ID";
      if (initialItem) videoUrl.value = initialItem.video_url || "";
    } else {
      const fileInput = document.createElement("input");
      fileInput.id = `item-file-${id}`;
      fileInput.type = "file";
      fileInput.accept = accepts[kind];
      fileInput.multiple = kind === "gallery";
      fileInput.setAttribute("aria-label", `${itemLabels[kind]} files`);
      block.append(fileInput);
      const selected = document.createElement("ul");
      selected.className = "selected-files";
      selected.setAttribute("aria-label", "Selected files");
      fileInput.addEventListener("change", () =>
        refreshSelectedFiles(block, fileInput, selected),
      );
      if (kind === "gallery") {
        const existing = document.createElement("ul");
        existing.className = "existing-files";
        existing.setAttribute("aria-label", "Existing gallery images");
        (initialItem?.media || []).forEach((media) => {
          const row = document.createElement("li");
          row.className = "existing-file-row";
          row.dataset.file = media.file;
          const filename = document.createElement("span");
          filename.textContent = media.file;
          const alt = document.createElement("input");
          alt.type = "text";
          alt.value = media.alt || "";
          alt.setAttribute("aria-label", `Alt text for ${media.file} (optional)`);
          const label = document.createElement("label");
          label.append("Alt text (optional) ", alt);
          row.append(filename, label);
          row.append(
            makeButton("Remove image", `Remove ${media.file} from this gallery`, () =>
              row.remove(),
            ),
          );
          existing.append(row);
        });
        block.append(existing);
      } else if (initialItem?.file) {
        const existing = document.createElement("p");
        existing.className = "existing-file";
        existing.dataset.file = initialItem.file;
        existing.textContent = `Current file: ${initialItem.file}. Choose a file to replace it.`;
        block.append(existing);
      }
      block.append(selected);
    }

    const actions = document.createElement("div");
    actions.className = "item-actions";
    actions.append(
      makeButton("Move up", `Move ${itemLabels[kind]} item up`, () => {
        const previous = row.previousElementSibling;
        if (previous) itemList.insertBefore(row, previous);
      }),
      makeButton("Move down", `Move ${itemLabels[kind]} item down`, () => {
        const next = row.nextElementSibling;
        if (next) itemList.insertBefore(next, row);
      }),
      makeButton("Remove", `Remove ${itemLabels[kind]} item`, () => row.remove()),
    );
    block.append(actions);
    row.append(block);
    itemList.append(row);
    title.focus();
  }

  document.querySelectorAll("[data-add]").forEach((button) => {
    button.addEventListener("click", () => addItem(button.dataset.add));
  });

  postTitle.addEventListener("input", updateGeneratedSlug);
  postSlug.addEventListener("input", () => {
    slugWasEdited = postSlug.value.length > 0;
    updateGeneratedSlug();
  });
  postTime.addEventListener("input", () => {
    updateUtcDisplay();
    updateGeneratedSlug();
  });
  const deployButton = document.querySelector("#deploy-button");
  if (deployButton) {
    deployButton.addEventListener("click", async () => {
      const projectName = deployButton.dataset.projectName;
      const branch = deployButton.dataset.branch;
      if (
        !window.confirm(
          `Deploy the published build to Cloudflare Pages project ${projectName} on branch ${branch}? Drafts are excluded.`,
        )
      ) {
        return;
      }

      const deployMessage = document.querySelector("#deploy-message");
      const formData = new FormData();
      formData.append("csrf_token", form.elements.csrf_token.value);
      deployButton.disabled = true;
      deployMessage.textContent = "Building and deploying the published site…";

      try {
        const response = await fetch("/api/deploy", {
          method: "POST",
          body: formData,
        });
        const result = await response.json();
        if (!response.ok) {
          throw new Error(result.error || "Unable to deploy the site.");
        }
        deployMessage.textContent = `Deployment complete.\n${result.output}`;
      } catch (error) {
        deployMessage.textContent = error.message || "Unable to deploy the site.";
      } finally {
        deployButton.disabled = false;
      }
    });
  }
  const buildSiteForm = document.querySelector("#build-site-form");
  if (buildSiteForm) {
    buildSiteForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const buildButton = buildSiteForm.querySelector("button");
      const buildSiteMessage = document.querySelector("#build-site-message");
      const formData = new FormData();
      formData.append("csrf_token", buildSiteForm.elements.csrf_token.value);
      buildButton.disabled = true;
      buildSiteMessage.textContent = "Building the published site…";

      try {
        const response = await fetch("/api/build", {
          method: "POST",
          body: formData,
        });
        const result = await response.json();
        if (!response.ok) {
          throw new Error(result.error || "Unable to build the published site.");
        }
        buildSiteMessage.textContent =
          `Built ${result.published} published post(s), skipped ${result.drafts} draft(s), to ${result.output}.`;
      } catch (error) {
        buildSiteMessage.textContent =
          error.message || "Unable to build the published site.";
      } finally {
        buildButton.disabled = false;
      }
    });
  }
  async function buildAndOpenSite(button, includeDrafts) {
    const previewWindow = window.open("about:blank", "_blank");
    if (previewWindow) previewWindow.opener = null;

    const builtSiteMessage = document.querySelector("#built-site-message");
    const formData = new FormData();
    formData.append("csrf_token", form.elements.csrf_token.value);
    formData.append("include_drafts", includeDrafts ? "yes" : "no");
    const siteType = includeDrafts ? "draft-inclusive preview" : "published site";
    button.disabled = true;
    builtSiteMessage.textContent = `Building the ${siteType}…`;

    try {
      const response = await fetch("/api/built-site-preview", {
        method: "POST",
        body: formData,
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error || "Unable to build or open the site.");
      }

      if (previewWindow) {
        previewWindow.location.replace(result.url);
        builtSiteMessage.textContent =
          `Built the ${siteType} in ${result.output} and opened it in a new window.`;
      } else {
        const link = document.createElement("a");
        link.href = result.url;
        link.target = "_blank";
        link.rel = "noopener";
        link.textContent = `Open the ${siteType}`;
        builtSiteMessage.replaceChildren(
          document.createTextNode(
            `Built the ${siteType} in ${result.output}. Pop-ups are blocked; `,
          ),
          link,
          document.createTextNode("."),
        );
      }
    } catch (error) {
      if (previewWindow && !previewWindow.closed) previewWindow.close();
      builtSiteMessage.textContent =
        error.message || "Unable to build or open the site.";
    } finally {
      button.disabled = false;
    }
  }
  document
    .querySelector("#open-built-site")
    .addEventListener("click", (event) => {
      buildAndOpenSite(event.currentTarget, false);
    });
  document
    .querySelector("#open-draft-preview")
    .addEventListener("click", (event) => {
      buildAndOpenSite(event.currentTarget, true);
    });
  const initialPost = form.dataset.initialPost
    ? JSON.parse(form.dataset.initialPost)
    : null;
  if (initialPost) {
    form.dataset.revision = initialPost._revision;
    postTitle.value = initialPost.title || "";
    postSlug.value = initialPost.slug;
    postTime.value = localDateTimeValue(new Date(initialPost.timestamp));
    form.elements.status.value = initialPost.status;
    form.elements.summary.value = initialPost.summary || "";
    slugWasEdited = true;
    itemList.replaceChildren();
    initialPost.items.forEach((item) => addItem(item.type, item));
  } else {
    postTime.value = localDateTimeValue();
  }
  if (!itemList.children.length) addItem("text");
  updateUtcDisplay();
  updateGeneratedSlug();

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    updateGeneratedSlug();
    if (!form.reportValidity()) return;

    const formData = new FormData();
    formData.append("csrf_token", form.elements.csrf_token.value);
    const timestamp = timestampFromLocal(postTime.value);
    const items = [];
    let fileIndex = 0;

    for (const row of itemList.children) {
      const block = row.querySelector(".item-card");
      const kind = block.dataset.kind;
      const title = block.querySelector('[data-role="item-title"]').value;
      if (kind === "text") {
        const html = block.querySelector(".rich-editor").innerHTML;
        if (!html.trim()) {
          statusMessage.textContent = "Text items cannot be empty.";
          block.querySelector(".rich-editor").focus();
          return;
        }
        items.push({ type: "text", title, html });
        continue;
      }

      if (kind === "youtube") {
        const videoUrl = block.querySelector('[data-role="youtube-url"]').value.trim();
        if (!videoUrl) {
          statusMessage.textContent = "Enter a YouTube video URL or ID.";
          block.querySelector('[data-role="youtube-url"]').focus();
          return;
        }
        items.push({ type: "youtube", title, video_url: videoUrl });
        continue;
      }

      const files = Array.from(block.querySelector('input[type="file"]').files || []);
      if (kind === "gallery") {
        const media = Array.from(block.querySelectorAll(".existing-file-row")).map(
          (row) => ({
            file: row.dataset.file,
            alt: row.querySelector("input").value,
          }),
        );
        if (!files.length && !media.length) {
          statusMessage.textContent = "Choose or keep at least one gallery image.";
          block.querySelector('input[type="file"]').focus();
          return;
        }
        files.forEach((file, index) => {
          const key = `asset-${fileIndex++}`;
          formData.append(key, file, file.name);
          media.push({
            file_key: key,
            alt:
              block.querySelectorAll(".selected-files [data-alt-index]")[index]
                ?.value || "",
          });
        });
        items.push({ type: kind, title, media });
        continue;
      }
      const existing = block.querySelector(".existing-file");
      if (!files.length && !existing) {
        statusMessage.textContent = `Choose a file for each ${itemLabels[kind]} item.`;
        block.querySelector('input[type="file"]').focus();
        return;
      }
      if (files.length) {
        const key = `asset-${fileIndex++}`;
        formData.append(key, files[0], files[0].name);
        items.push({ type: kind, title, file_key: key });
      } else {
        items.push({ type: kind, title, file: existing.dataset.file });
      }
    }

    if (!items.length) {
      statusMessage.textContent = "Add at least one content item.";
      return;
    }

    formData.append(
      "payload",
      JSON.stringify({
        title: postTitle.value,
        slug: postSlug.value,
        timestamp,
        status: form.elements.status.value,
        summary: form.elements.summary.value,
        revision: form.dataset.revision || null,
        items,
      }),
    );
    const saveButton = document.querySelector("#save-button");
    saveButton.disabled = true;
    statusMessage.textContent = "Saving post and building the site…";

    try {
      const editingSlug = form.dataset.editSlug;
      const response = await fetch(
        editingSlug ? `/api/posts/${encodeURIComponent(editingSlug)}` : "/api/posts",
        {
        method: editingSlug ? "PUT" : "POST",
        body: formData,
        },
      );
      const result = await response.json();
      if (!response.ok && !result.saved) {
        throw new Error(result.error || result.build_error || "Unable to save post.");
      }
      if (result.revision) form.dataset.revision = result.revision;

      if (result.build_error) {
        statusMessage.textContent =
          `Post saved to ${result.post}, but the site build failed: ${result.build_error}`;
        return;
      }
      if (result.preview_error) {
        statusMessage.textContent =
          `Post saved and deployable site built, but the draft-inclusive preview failed: ${result.preview_error}`;
        return;
      }
      statusMessage.textContent =
        `Saved ${result.post}. Build contains ${result.published} published post(s) and ${result.drafts} draft(s).`;

      const preview = document.querySelector("#preview-section");
      preview.hidden = false;
      const previewUrl = `/preview/?refresh=${Date.now()}`;
      document.querySelector("#open-preview").href = previewUrl;
      document.querySelector("#preview-frame").src = previewUrl;
      document.querySelector("#preview-message").textContent =
        result.drafts > 0 &&
        form.elements.status.value === "draft"
          ? "Drafts appear in this local preview only; they are not included in build/ for deployment."
          : "This local preview is below. Only published posts are included in build/ for deployment.";
      preview.scrollIntoView({
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "auto"
          : "smooth",
        block: "start",
      });
    } catch (error) {
      statusMessage.textContent = error.message || "Unable to save post.";
    } finally {
      saveButton.disabled = false;
    }
  });
})();
