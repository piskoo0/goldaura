function renderPageBadge(page) {
  var status = String(page.status || "live");
  return '<span class="builder-page-item__badge">' + status + "</span>";
}

function renderPageItem(page, activePageKey) {
  var isActive = page.page_key === activePageKey;
  return [
    '<button type="button" class="builder-page-item' + (isActive ? " is-active" : "") + '" data-page-key="' + page.page_key + '">',
    '<span class="builder-page-item__icon"><i class="bi ' + (page.icon || "bi-file-earmark") + '"></i></span>',
    '<span class="builder-page-item__copy">',
    "<strong>" + page.title + "</strong>",
    "<small>" + (page.rule || page.endpoint || page.page_key) + "</small>",
    "</span>",
    renderPageBadge(page),
    "</button>",
  ].join("");
}

export function createPagesModule(core) {
  var dom = core.dom;
  var store = core.store;
  var api = core.api;

  function loadPage(pageKey) {
    if (!pageKey) {
      return;
    }
    store.actions.setFeedback("Loading page...");
    store.actions.setPreviewLoading(true);
    api.loadPage(pageKey)
      .then(function (payload) {
        store.actions.loadPagePayload(payload, { resetHistory: true });
        store.actions.setFeedback("Page loaded.");
      })
      .catch(function (_error) {
        store.actions.setFeedback("Unable to load page.");
      })
      .finally(function () {
        store.actions.setPreviewLoading(false);
      });
  }

  return {
    mount: function mount() {
      if (dom.pageList) {
        dom.pageList.addEventListener("click", function (event) {
          var button = event.target.closest("[data-page-key]");
          if (!button) {
            return;
          }
          loadPage(button.getAttribute("data-page-key"));
        });
      }

      if (dom.pageSelect) {
        dom.pageSelect.addEventListener("change", function () {
          loadPage(dom.pageSelect.value);
        });
      }
    },

    render: function render(state) {
      var pages = state.collections.pages || [];
      var page = state.builderState.page || {};
      var activePageKey = page.page_key || state.config.initialPage || "";

      if (dom.pageList) {
        dom.pageList.innerHTML = pages.length
          ? pages.map(function (item) { return renderPageItem(item, activePageKey); }).join("")
          : '<div class="builder-empty-card"><h4>No pages</h4><p>The page registry is empty.</p></div>';
      }

      if (dom.pageSelect) {
        dom.pageSelect.innerHTML = pages.map(function (item) {
          var selected = item.page_key === activePageKey ? ' selected' : "";
          return '<option value="' + item.page_key + '"' + selected + ">" + item.title + "</option>";
        }).join("");
      }
    },
  };
}
