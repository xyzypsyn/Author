(() => {
  const postDetails = Array.from(document.querySelectorAll(".post-entry"));
  const toggleAllPostsButton = document.querySelector("#toggle-all-posts");

  if (toggleAllPostsButton && postDetails.length) {
    const updateToggleAllButton = () => {
      const allOpen = postDetails.every((details) => details.open);
      toggleAllPostsButton.textContent = allOpen ? "Close all posts" : "Open all posts";
      toggleAllPostsButton.setAttribute("aria-expanded", String(allOpen));
    };

    toggleAllPostsButton.addEventListener("click", () => {
      const shouldOpen = postDetails.some((details) => !details.open);
      postDetails.forEach((details) => {
        details.open = shouldOpen;
      });
      updateToggleAllButton();
    });
    postDetails.forEach((details) => {
      details.addEventListener("toggle", updateToggleAllButton);
    });
    updateToggleAllButton();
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
    image.src = selected.currentSrc || selected.src;
    image.alt = selected.alt;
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
      const buttons = Array.from(dialog.querySelectorAll("button:not([hidden])"));
      const first = buttons[0];
      const last = buttons[buttons.length - 1];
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
