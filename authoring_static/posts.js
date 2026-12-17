(() => {
  document.querySelectorAll(".delete-post-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (form.dataset.confirmed === "true") return;
      event.preventDefault();

      const title = form.dataset.postTitle || "this post";
      if (
        !window.confirm(
          `Permanently delete "${title}" and all media owned by this post? This cannot be undone.`,
        )
      ) {
        return;
      }

      form.dataset.confirmed = "true";
      form.elements.confirm.value = "yes";
      form.submit();
    });
  });
})();
