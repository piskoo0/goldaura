function assetMatchesFilter(asset, filter) {
  if (!filter || filter === "all") {
    return true;
  }
  return asset.kind === filter;
}

function getVisibleAssets(state) {
  var query = String(state.ui.assetSearchQuery || "").toLowerCase().trim();
  return (state.collections.assets || []).filter(function (asset) {
    if (!assetMatchesFilter(asset, state.ui.currentAssetFilter)) {
      return false;
    }
    if (!query) {
      return true;
    }
    return [asset.name, asset.kind, asset.path].some(function (value) {
      return String(value || "").toLowerCase().indexOf(query) >= 0;
    });
  });
}

function renderAssetCard(asset) {
  var media = asset.kind === "video"
    ? '<video class="builder-asset-card__video" muted playsinline><source src="' + asset.url + '"></video>'
    : '<img src="' + asset.url + '" alt="' + asset.name + '">';

  return [
    '<article class="builder-asset-card" data-asset-path="' + asset.path + '" data-asset-url="' + asset.url + '">',
    '<div class="builder-asset-card__thumb">' + media + "</div>",
    '<div class="builder-asset-card__copy">',
    "<strong>" + asset.name + "</strong>",
    "<span>" + asset.kind + "</span>",
    "</div>",
    '<div class="builder-asset-card__actions">',
    '<button type="button" data-asset-action="apply"><i class="bi bi-box-arrow-in-down-right"></i><span>Apply</span></button>',
    '<a href="' + asset.url + '" target="_blank" rel="noopener"><i class="bi bi-arrows-fullscreen"></i><span>Open</span></a>',
    "</div>",
    "</article>",
  ].join("");
}

export function createAssetsModule(core) {
  var dom = core.dom;
  var store = core.store;
  var api = core.api;

  function applyAsset(assetPath) {
    if (!assetPath) {
      return;
    }
    var state = store.getState();
    if (!state.ui.selection.sectionId) {
      store.actions.setFeedback("Select a section or mapped image before applying an asset.");
      return;
    }
    store.actions.applyAssetToSelection(assetPath);
    store.actions.pushHistorySnapshot();
    store.actions.setFeedback("Asset applied to the current selection.");
  }

  return {
    mount: function mount() {
      if (dom.assetSearch) {
        dom.assetSearch.addEventListener("input", function () {
          store.actions.setAssetSearch(dom.assetSearch.value || "");
        });
      }

      dom.assetFilterButtons.forEach(function (button) {
        button.addEventListener("click", function () {
          store.actions.setAssetFilter(button.getAttribute("data-builder-asset-filter") || "all");
        });
      });

      if (dom.assetUpload) {
        dom.assetUpload.addEventListener("change", function () {
          var file = dom.assetUpload.files && dom.assetUpload.files[0];
          if (!file) {
            return;
          }
          store.actions.setFeedback("Uploading asset...");
          api.uploadAsset(file)
            .then(function (payload) {
              if (Array.isArray(payload.assets)) {
                store.actions.replaceAssets(payload.assets);
              }
              store.actions.setFeedback("Asset uploaded.");
            })
            .catch(function () {
              store.actions.setFeedback("Asset upload failed.");
            })
            .finally(function () {
              dom.assetUpload.value = "";
            });
        });
      }

      if (dom.assetList) {
        dom.assetList.addEventListener("click", function (event) {
          var actionButton = event.target.closest("[data-asset-action='apply']");
          if (!actionButton) {
            return;
          }
          var card = actionButton.closest("[data-asset-path]");
          applyAsset(card ? (card.getAttribute("data-asset-path") || card.getAttribute("data-asset-url") || "") : "");
        });
      }
    },

    render: function render(state) {
      var visibleAssets = getVisibleAssets(state);
      var allAssets = state.collections.assets || [];

      if (dom.assetSummary) {
        dom.assetSummary.textContent = visibleAssets.length + " visible assets";
      }

      dom.assetFilterCounts.forEach(function (countNode) {
        var filter = countNode.getAttribute("data-builder-asset-filter-count") || "all";
        var count = allAssets.filter(function (asset) {
          return assetMatchesFilter(asset, filter);
        }).length;
        countNode.textContent = String(filter === "all" ? allAssets.length : count);
      });

      dom.assetFilterButtons.forEach(function (button) {
        var isActive = button.getAttribute("data-builder-asset-filter") === state.ui.currentAssetFilter;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-pressed", isActive ? "true" : "false");
      });

      if (dom.assetList) {
        dom.assetList.innerHTML = visibleAssets.length
          ? visibleAssets.map(renderAssetCard).join("")
          : '<div class="builder-empty-card"><h4>No assets found</h4><p>Try a different search or upload a new file.</p></div>';
      }
    },
  };
}
