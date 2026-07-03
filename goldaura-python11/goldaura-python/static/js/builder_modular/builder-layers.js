function getVisibilitySelectorCandidates(sectionId) {
  return [
    '[data-cms-section-id="' + sectionId + '"], [data-builder-section-id="' + sectionId + '"]',
    '[data-cms-section-id="' + sectionId + '"]',
    '[data-builder-section-id="' + sectionId + '"]',
  ];
}

function isSectionVisible(state, sectionId) {
  var currentDevice = state.ui.currentDevice || "desktop";
  var elements = state.builderState.data.elements || [];
  var selectors = getVisibilitySelectorCandidates(sectionId);
  var element = elements.find(function (item) {
    return selectors.indexOf(item.selector) >= 0;
  });
  var styles = element && element.styles && element.styles[currentDevice] ? element.styles[currentDevice] : {};
  return styles.display !== "none";
}

function isSectionLocked(state, sectionId) {
  return (state.ui.lockedSectionIds || []).indexOf(sectionId) >= 0;
}

function getLayerTypeLabel(section) {
  var type = String(section.type || "section");
  return type
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, function (character) { return character.toUpperCase(); });
}

function renderActionButton(action, icon, title, isActive, isDanger) {
  return [
    '<button type="button" class="builder-layer-item__action',
    isActive ? " is-active" : "",
    isDanger ? " is-danger" : "",
    '" data-layer-action="', action, '" title="', title, '" aria-label="', title, '">',
    '<i class="bi ', icon, '"></i>',
    "</button>",
  ].join("");
}

function renderLayer(section, index, selection, state) {
  var isActive = selection.sectionId === section.id;
  var visible = isSectionVisible(state, section.id);
  var locked = isSectionLocked(state, section.id);

  return [
    '<article class="builder-layer-item',
    isActive ? " is-active" : "",
    visible ? "" : " is-hidden",
    locked ? " is-locked" : "",
    '" data-section-id="', section.id, '" draggable="true">',
    '<button type="button" class="builder-layer-item__main" data-layer-select="', section.id, '">',
    '<span class="builder-layer-item__index">', String(index + 1).padStart(2, "0"), "</span>",
    '<span class="builder-layer-item__copy">',
    "<small>", getLayerTypeLabel(section), "</small>",
    "<strong>", (section.title || section.eyebrow || getLayerTypeLabel(section)), "</strong>",
    "</span>",
    '<span class="builder-layer-item__badges">',
    locked ? '<span class="builder-layer-item__badge"><i class="bi bi-lock-fill"></i> Locked</span>' : "",
    visible ? "" : '<span class="builder-layer-item__badge"><i class="bi bi-eye-slash"></i> Hidden</span>',
    "</span>",
    "</button>",
    '<div class="builder-layer-item__actions">',
    renderActionButton("visibility", visible ? "bi-eye" : "bi-eye-slash", visible ? "Hide on current device" : "Show on current device", !visible, false),
    renderActionButton("lock", locked ? "bi-unlock" : "bi-lock", locked ? "Unlock layer" : "Lock layer", locked, false),
    renderActionButton("duplicate", "bi-copy", "Duplicate layer", false, false),
    renderActionButton("delete", "bi-trash3", "Delete layer", false, true),
    "</div>",
    "</article>",
  ].join("");
}

export function createLayersModule(core) {
  var dom = core.dom;
  var store = core.store;
  var draggedSectionId = "";

  function clearDropTargets() {
    if (!dom.layerList) {
      return;
    }
    Array.prototype.forEach.call(dom.layerList.querySelectorAll(".builder-layer-item"), function (item) {
      item.classList.remove("is-drop-target");
    });
  }

  function handleAction(sectionId, action) {
    if (!sectionId || !action) {
      return;
    }

    if (action === "visibility") {
      store.actions.toggleSectionVisibility(sectionId);
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Layer visibility updated for this device.");
      return;
    }

    if (action === "lock") {
      store.actions.toggleSectionLock(sectionId);
      store.actions.setFeedback("Layer lock updated.");
      return;
    }

    store.actions.setSelection(sectionId);

    if (action === "duplicate") {
      store.actions.duplicateSelectedSection();
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Layer duplicated.");
      return;
    }

    if (action === "delete") {
      store.actions.deleteSelectedSection();
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Layer deleted.");
    }
  }

  return {
    mount: function mount() {
      if (!dom.layerList) {
        return;
      }

      dom.layerList.addEventListener("click", function (event) {
        var actionButton = event.target.closest("[data-layer-action]");
        if (actionButton) {
          var actionCard = actionButton.closest("[data-section-id]");
          handleAction(actionCard ? actionCard.getAttribute("data-section-id") || "" : "", actionButton.getAttribute("data-layer-action") || "");
          return;
        }

        var button = event.target.closest("[data-layer-select]");
        if (!button) {
          return;
        }
        store.actions.setSelection(button.getAttribute("data-layer-select") || "");
      });

      dom.layerList.addEventListener("dragstart", function (event) {
        var card = event.target.closest("[data-section-id]");
        if (!card || !event.dataTransfer) {
          return;
        }
        draggedSectionId = card.getAttribute("data-section-id") || "";
        if (isSectionLocked(store.getState(), draggedSectionId)) {
          event.preventDefault();
          store.actions.setFeedback("Unlock this layer before moving it.");
          draggedSectionId = "";
          return;
        }
        event.dataTransfer.effectAllowed = "move";
        event.dataTransfer.setData("text/plain", draggedSectionId);
      });

      dom.layerList.addEventListener("dragover", function (event) {
        if (!draggedSectionId) {
          return;
        }
        event.preventDefault();
        if (event.dataTransfer) {
          event.dataTransfer.dropEffect = "move";
        }
        var card = event.target.closest("[data-section-id]");
        if (card) {
          clearDropTargets();
          card.classList.add("is-drop-target");
        }
      });

      dom.layerList.addEventListener("drop", function (event) {
        var card = event.target.closest("[data-section-id]");
        if (!card) {
          return;
        }
        event.preventDefault();
        var targetId = card.getAttribute("data-section-id") || "";
        if (draggedSectionId && targetId && draggedSectionId !== targetId && !isSectionLocked(store.getState(), targetId)) {
          store.actions.reorderSections(draggedSectionId, targetId, "after");
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Layer reordered.");
        }
        draggedSectionId = "";
        clearDropTargets();
      });

      dom.layerList.addEventListener("dragend", function () {
        draggedSectionId = "";
        clearDropTargets();
      });
    },

    render: function render(state) {
      var sections = state.builderState.data.sections || [];
      if (dom.layerSummary) {
        dom.layerSummary.textContent = sections.length
          ? sections.length + " sections on this page. Visibility is device-aware."
          : "This page does not have any builder sections yet.";
      }
      if (dom.layerList) {
        dom.layerList.innerHTML = sections.length
          ? sections.map(function (section, index) {
              return renderLayer(section, index, state.ui.selection, state);
            }).join("")
          : '<div class="builder-empty-card"><h4>No layers</h4><p>Drop a component into the canvas to create the first section.</p></div>';
      }
    },
  };
}
