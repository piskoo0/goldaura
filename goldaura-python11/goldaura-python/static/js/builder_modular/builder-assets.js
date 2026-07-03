function assetMatchesFilter(asset, filter) {
  if (!filter || filter === "all") {
    return true;
  }
  if (filter === "recent") {
    return true;
  }
  if (filter === "folder") {
    return true;
  }
  return asset.kind === filter;
}

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function highlightMatch(value, query) {
  var text = String(value || "");
  if (!query) {
    return escapeHtml(text);
  }
  var lower = text.toLowerCase();
  var index = lower.indexOf(query);
  if (index < 0) {
    return escapeHtml(text);
  }
  return [
    escapeHtml(text.slice(0, index)),
    "<mark>",
    escapeHtml(text.slice(index, index + query.length)),
    "</mark>",
    escapeHtml(text.slice(index + query.length)),
  ].join("");
}

function getVisibleAssets(state) {
  var query = String(state.ui.assetSearchQuery || "").toLowerCase().trim();
  return (state.collections.assets || []).filter(function (asset) {
    if (!assetMatchesFilter(asset, state.ui.currentAssetFilter)) {
      return false;
    }
    if (state.ui.currentAssetFilter === "recent" && (state.ui.recentAssetIds || []).indexOf(asset.path || asset.url || "") < 0) {
      return false;
    }
    if (state.ui.currentAssetFilter === "folder" && !deriveAssetFolder(asset)) {
      return false;
    }
    if (!query) {
      return true;
    }
    return [asset.name, asset.kind, asset.path, deriveAssetFolder(asset)].some(function (value) {
      return String(value || "").toLowerCase().indexOf(query) >= 0;
    });
  });
}

function deriveAssetFolder(asset) {
  var source = String(asset.path || asset.url || "").split(/[\\/]/).filter(Boolean);
  if (source.length >= 2) {
    return source[source.length - 2];
  }
  return asset.kind === "video" ? "Motion" : "Library";
}

function renderAssetCard(asset, query, state) {
  var folder = deriveAssetFolder(asset);
  var assetKey = asset.path || asset.url || "";
  var isSelected = (state.ui.selectedAssetIds || []).indexOf(assetKey) >= 0;
  var isRecent = (state.ui.recentAssetIds || []).indexOf(assetKey) >= 0;
  var media = asset.kind === "video"
    ? '<video class="builder-asset-card__video" muted playsinline preload="metadata"><source src="' + asset.url + '"></video>'
    : '<img src="' + asset.url + '" alt="' + asset.name + '">';

  return [
    '<article class="builder-asset-card',
    isSelected ? ' is-selected' : '',
    '" data-asset-path="' + asset.path + '" data-asset-url="' + asset.url + '" data-asset-key="' + assetKey + '" draggable="true">',
    '<div class="builder-asset-card__thumb">',
    media,
    '<div class="builder-asset-card__overlay">',
    '<span class="builder-asset-card__folder"><i class="bi bi-folder2-open"></i>' + escapeHtml(folder) + "</span>",
    '<span class="builder-asset-card__kind">' + escapeHtml(asset.kind) + "</span>",
    isRecent ? '<span class="builder-asset-card__recent"><i class="bi bi-stars"></i>Recent</span>' : "",
    "</div>",
    "</div>",
    '<div class="builder-asset-card__copy">',
    "<strong>" + highlightMatch(asset.name, query) + "</strong>",
    "<span>" + escapeHtml(asset.path || asset.url || "") + "</span>",
    "</div>",
    '<div class="builder-asset-card__actions">',
    '<button type="button" data-asset-action="apply"><i class="bi bi-box-arrow-in-down-right"></i><span>Apply</span></button>',
    '<button type="button" data-asset-action="preview"><i class="bi bi-arrows-fullscreen"></i><span>Preview</span></button>',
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

      dom.assetViewButtons.forEach(function (button) {
        button.addEventListener("click", function () {
          store.actions.setAssetView(button.getAttribute("data-builder-asset-view") || "grid");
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
                var uploadedName = String(file.name || "").toLowerCase();
                var matchedAsset = payload.assets.find(function (asset) {
                  return String(asset.name || "").toLowerCase() === uploadedName || String(asset.path || "").toLowerCase().indexOf(uploadedName) >= 0;
                }) || payload.assets[0];
                if (matchedAsset) {
                  store.actions.rememberRecentAsset(matchedAsset.path || matchedAsset.url || "");
                }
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
          var card = event.target.closest("[data-asset-key]");
          var actionButton = event.target.closest("[data-asset-action='apply']");
          if (actionButton) {
            var actionCard = actionButton.closest("[data-asset-path]");
            applyAsset(actionCard ? (actionCard.getAttribute("data-asset-path") || actionCard.getAttribute("data-asset-url") || "") : "");
            return;
          }
          var previewButton = event.target.closest("[data-asset-action='preview']");
          if (previewButton) {
            var previewCard = previewButton.closest("[data-asset-url]");
            var previewUrl = previewCard ? previewCard.getAttribute("data-asset-url") || "" : "";
            if (previewUrl) {
              window.open(previewUrl, "_blank", "noopener");
            }
            return;
          }
          if (card) {
            store.actions.toggleAssetSelection(card.getAttribute("data-asset-key") || "", event.shiftKey || event.ctrlKey || event.metaKey);
            card.classList.toggle("is-peeked");
          }
        });

        dom.assetList.addEventListener("dblclick", function (event) {
          var card = event.target.closest("[data-asset-path]");
          if (!card) {
            return;
          }
          applyAsset(card.getAttribute("data-asset-path") || card.getAttribute("data-asset-url") || "");
        });

        dom.assetList.addEventListener("dragstart", function (event) {
          var card = event.target.closest("[data-asset-path]");
          if (!card || !event.dataTransfer) {
            return;
          }
          var assetPath = card.getAttribute("data-asset-path") || card.getAttribute("data-asset-url") || "";
          store.actions.toggleAssetSelection(card.getAttribute("data-asset-key") || "", false);
          event.dataTransfer.effectAllowed = "copy";
          event.dataTransfer.setData("application/x-builder-asset", assetPath);
          if (dom.dragGhost) {
            dom.dragGhost.hidden = false;
            dom.dragGhost.textContent = card.querySelector("strong") ? card.querySelector("strong").textContent : "Asset";
            event.dataTransfer.setDragImage(dom.dragGhost, 20, 20);
          }
        });

        dom.assetList.addEventListener("dragend", function () {
          if (dom.dragGhost) {
            dom.dragGhost.hidden = true;
            dom.dragGhost.textContent = "";
          }
        });

        dom.assetList.addEventListener("mouseover", function (event) {
          var card = event.target.closest(".builder-asset-card");
          var video = card ? card.querySelector("video") : null;
          if (video && typeof video.play === "function") {
            video.play().catch(function () {});
          }
        });

        dom.assetList.addEventListener("mouseout", function (event) {
          var card = event.target.closest(".builder-asset-card");
          var video = card ? card.querySelector("video") : null;
          if (video) {
            video.pause();
            video.currentTime = 0;
          }
        });
      }
    },

    render: function render(state) {
      var visibleAssets = getVisibleAssets(state);
      var allAssets = state.collections.assets || [];
      var query = String(state.ui.assetSearchQuery || "").toLowerCase().trim();
      var imageCount = allAssets.filter(function (asset) { return asset.kind === "image"; }).length;
      var videoCount = allAssets.filter(function (asset) { return asset.kind === "video"; }).length;
      var folderCount = new Set(allAssets.map(deriveAssetFolder)).size;

      if (dom.assetSummary) {
        dom.assetSummary.textContent = visibleAssets.length + " assets visible • " + (state.ui.selectedAssetIds || []).length + " selected • " + folderCount + " folders • " + imageCount + " images • " + videoCount + " videos";
      }

      dom.assetFilterCounts.forEach(function (countNode) {
        var filter = countNode.getAttribute("data-builder-asset-filter-count") || "all";
        var count;
        if (filter === "folder") {
          count = folderCount;
        } else if (filter === "recent") {
          count = (state.ui.recentAssetIds || []).length;
        } else {
          count = allAssets.filter(function (asset) {
            return assetMatchesFilter(asset, filter);
          }).length;
        }
        countNode.textContent = String(filter === "all" ? allAssets.length : count);
      });

      dom.assetFilterButtons.forEach(function (button) {
        var isActive = button.getAttribute("data-builder-asset-filter") === state.ui.currentAssetFilter;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-pressed", isActive ? "true" : "false");
      });

      dom.assetViewButtons.forEach(function (button) {
        var isActive = button.getAttribute("data-builder-asset-view") === state.ui.currentAssetView;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-pressed", isActive ? "true" : "false");
      });

      if (dom.assetList) {
        dom.assetList.classList.toggle("builder-asset-list--list", state.ui.currentAssetView === "list");
        dom.assetList.innerHTML = visibleAssets.length
          ? visibleAssets.map(function (asset) {
              return renderAssetCard(asset, query, state);
            }).join("")
          : '<div class="builder-empty-card"><h4>No assets found</h4><p>Try a different search or upload a new file.</p></div>';
      }
    },
  };
}
