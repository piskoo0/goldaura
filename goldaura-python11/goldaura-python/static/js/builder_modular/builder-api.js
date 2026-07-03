function parseJson(response) {
  if (!response.ok) {
    throw new Error("Request failed with status " + response.status + ".");
  }
  return response.json();
}

function replacePagePlaceholder(url, pageKey) {
  return String(url || "").replace("__page_key__", encodeURIComponent(pageKey));
}

export function createBuilderApi(config) {
  return {
    loadPage: function loadPage(pageKey) {
      return fetch(replacePagePlaceholder(config.pageApiBase, pageKey), {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      }).then(parseJson);
    },

    saveDraft: function saveDraft(pageKey, payload) {
      return fetch(replacePagePlaceholder(config.draftApiBase, pageKey), {
        method: "POST",
        credentials: "same-origin",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      }).then(parseJson);
    },

    publishPage: function publishPage(pageKey, payload) {
      return fetch(replacePagePlaceholder(config.publishApiBase, pageKey), {
        method: "POST",
        credentials: "same-origin",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      }).then(parseJson);
    },

    uploadAsset: function uploadAsset(file) {
      var formData = new FormData();
      formData.append("file", file);
      return fetch(config.mediaApi, {
        method: "POST",
        credentials: "same-origin",
        body: formData,
      }).then(parseJson);
    },
  };
}
