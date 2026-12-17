(() => {
  const postList = document.querySelector("#post-list");
  const loadOlderLink = document.querySelector("#load-older");
  const loadStatus = document.querySelector("#load-status");

  if (postList && loadOlderLink) {
    loadOlderLink.addEventListener("click", async (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
        return;
      }
      event.preventDefault();
      if (loadOlderLink.getAttribute("aria-busy") === "true") return;

      loadOlderLink.setAttribute("aria-busy", "true");
      if (loadStatus) loadStatus.textContent = "Loading older posts…";
      try {
        const response = await fetch(loadOlderLink.href);
        if (!response.ok) throw new Error(`Request failed (${response.status})`);
        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        const olderPosts = page.querySelectorAll("#post-list > .post");
        if (!olderPosts.length) throw new Error("The archive page contains no posts.");
        postList.append(...Array.from(olderPosts));

        const nextLink = page.querySelector("#load-older");
        if (nextLink) {
          loadOlderLink.href = nextLink.href;
        } else {
          loadOlderLink.remove();
        }
        if (loadStatus) {
          loadStatus.textContent = `Loaded ${olderPosts.length} older post${olderPosts.length === 1 ? "" : "s"}.`;
        }
      } catch {
        if (loadStatus) loadStatus.textContent = "Could not load posts. Use the link to open the archive page.";
        window.location.assign(loadOlderLink.href);
      } finally {
        loadOlderLink.removeAttribute("aria-busy");
      }
    });
  }

  const dialog = document.querySelector("#lightbox");
  if (!dialog || typeof dialog.showModal !== "function") return;

  const image = dialog.querySelector(".lightbox-image");
  const counter = dialog.querySelector(".lightbox-counter");
  const closeButton = dialog.querySelector(".lightbox-close");
  const previousButton = dialog.querySelector(".lightbox-prev");
  const nextButton = dialog.querySelector(".lightbox-next");
  let gallery = [];
  let currentIndex = 0;
  let activatedImage = null;

  function showImage(index) {
    if (!gallery.length) return;
    currentIndex = (index + gallery.length) % gallery.length;
    const selected = gallery[currentIndex];
    const originalSource = selected.currentSrc || selected.src;
    image.src = originalSource;
    image.alt = selected.alt;
    const downloadLink = dialog.querySelector(".lightbox-download");
    downloadLink.href = originalSource;
    downloadLink.download = selected.getAttribute("src")?.split("/").pop() || "image";
    counter.textContent = `${currentIndex + 1} / ${gallery.length}`;
    const multiple = gallery.length > 1;
    counter.hidden = !multiple;
    previousButton.hidden = !multiple;
    nextButton.hidden = !multiple;
  }

  document.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) return;
    const trigger = event.target.closest(".img-trigger");
    const selected = trigger?.querySelector("img");
    if (!selected || dialog.open) return;

    const row = selected.closest(".img-row");
    if (!row) return;
    gallery = Array.from(row.querySelectorAll(".img-row-item img"));
    activatedImage = trigger;
    showImage(gallery.indexOf(selected));
    dialog.showModal();
    closeButton.focus();
  });

  previousButton.addEventListener("click", () => showImage(currentIndex - 1));
  nextButton.addEventListener("click", () => showImage(currentIndex + 1));
  closeButton.addEventListener("click", () => dialog.close());

  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });

  dialog.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      showImage(currentIndex - 1);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      showImage(currentIndex + 1);
    } else if (event.key === "Tab") {
      const controls = Array.from(dialog.querySelectorAll("a[href], button:not([hidden])"));
      const first = controls[0];
      const last = controls[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  });

  dialog.addEventListener("close", () => {
    image.removeAttribute("src");
    if (activatedImage?.isConnected) activatedImage.focus();
    activatedImage = null;
    gallery = [];
  });
})();
