(() => {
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

  document.querySelectorAll(".delete-post-form").forEach((form) => {
    form.addEventListener("submit", async (event) => {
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
      const deleteButton = form.querySelector("button");
      const deleteMessage = form.querySelector(".delete-post-message");
      deleteButton.disabled = true;

      try {
        const response = await fetch(form.dataset.apiAction, {
          method: "POST",
          body: new FormData(form),
        });
        const result = await response.json();
        if (!response.ok) {
          throw new Error(result.error || "Unable to delete the post.");
        }
        window.location.assign("/posts");
      } catch (error) {
        form.dataset.confirmed = "false";
        form.elements.confirm.value = "";
        deleteButton.disabled = false;
        deleteMessage.textContent =
          error.message || "Unable to delete the post.";
      }
    });
  });
})();
