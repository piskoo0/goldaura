export function createToolbarModule(core) {
  var dom = core.dom;
  var store = core.store;
  var api = core.api;

  function persist(mode) {
    var state = store.getState();
    var pageKey = state.builderState.page && state.builderState.page.page_key;
    if (!pageKey) {
      store.actions.setFeedback("No active page selected.");
      return;
    }

    var payload = {
      data: state.builderState.data,
      seo: state.builderState.seo,
      note: mode === "publish" ? "Published from modular builder" : "Saved from modular builder",
    };

    store.actions.setFeedback(mode === "publish" ? "Publishing changes..." : "Saving draft...");

    var request = mode === "publish"
      ? api.publishPage(pageKey, payload)
      : api.saveDraft(pageKey, payload);

    request
      .then(function (response) {
        store.actions.loadPagePayload(response, { resetHistory: true });
        store.actions.setFeedback(mode === "publish" ? "Changes published." : "Draft saved.");
      })
      .catch(function (_error) {
        store.actions.setFeedback(mode === "publish" ? "Publish failed." : "Save failed.");
      });
  }

  return {
    mount: function mount() {
      dom.deviceButtons.forEach(function (button) {
        button.addEventListener("click", function () {
          store.actions.setDevice(button.getAttribute("data-builder-device") || "desktop");
        });
      });

      if (dom.saveButton) {
        dom.saveButton.addEventListener("click", function () {
          persist("draft");
        });
      }

      if (dom.publishButton) {
        dom.publishButton.addEventListener("click", function () {
          persist("publish");
        });
      }
    },

    render: function render(state) {
      dom.deviceButtons.forEach(function (button) {
        var isActive = button.getAttribute("data-builder-device") === state.ui.currentDevice;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-selected", isActive ? "true" : "false");
      });

      if (dom.feedback) {
        dom.feedback.textContent = state.ui.feedback;
      }
      if (dom.feedbackDisplay) {
        dom.feedbackDisplay.textContent = state.ui.feedback;
      }
    },
  };
}
