function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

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

function isLayerCollapsed(state, sectionId) {
  return (state.ui.collapsedLayerIds || []).indexOf(sectionId) >= 0;
}

function getLayerTypeLabel(section) {
  var type = String(section.type || "section");
  return type
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, function (character) { return character.toUpperCase(); });
}

function getLayerIcon(type) {
  var normalized = String(type || "").toLowerCase();
  if (/(hero|banner|cover|headline)/.test(normalized)) {
    return "bi-layout-text-window-reverse";
  }
  if (/(gallery|image|media)/.test(normalized)) {
    return "bi-image";
  }
  if (/(product|collection|grid|cards)/.test(normalized)) {
    return "bi-grid-3x3-gap";
  }
  if (/(feature|benefit|list)/.test(normalized)) {
    return "bi-stars";
  }
  if (/(testimonial|quote)/.test(normalized)) {
    return "bi-chat-quote";
  }
  if (/(cta|action|button)/.test(normalized)) {
    return "bi-cursor";
  }
  if (/(footer)/.test(normalized)) {
    return "bi-border-bottom";
  }
  return "bi-square";
}

function getElementIcon(type) {
  if (type === "image") {
    return "bi-image";
  }
  if (type === "link") {
    return "bi-link-45deg";
  }
  if (type === "section") {
    return "bi-bounding-box";
  }
  return "bi-type";
}

function normalizeQuery(query) {
  return String(query || "").toLowerCase().trim();
}

function valueMatchesQuery(query, value) {
  return String(value || "").toLowerCase().indexOf(query) >= 0;
}

function isSectionMatch(query, section) {
  if (!query) {
    return true;
  }
  return [section.title, section.eyebrow, section.type, section.id].some(function (value) {
    return valueMatchesQuery(query, value);
  });
}

function isElementMatch(query, element) {
  if (!query) {
    return true;
  }
  return [
    element.label,
    element.type,
    element.selector,
    element.content && element.content.text,
    element.content && element.content.alt,
    element.content && element.content.href,
  ].some(function (value) {
    return valueMatchesQuery(query, value);
  });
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

function getNestedElementsForSection(state, sectionId) {
  var selectors = getVisibilitySelectorCandidates(sectionId);
  return (state.builderState.data.elements || []).reduce(function (items, element, index) {
    var selector = String(element.selector || "");
    var isRoot = selectors.indexOf(selector) >= 0;
    var isChild = selectors.some(function (candidate) {
      return selector.indexOf(candidate + " ") === 0;
    });
    if (!isRoot && !isChild) {
      return items;
    }
    items.push({
      index: index,
      isRoot: isRoot,
      element: element,
    });
    return items;
  }, []);
}

function getVisibleSections(state) {
  var query = normalizeQuery(state.ui.layerSearchQuery);
  var sections = state.builderState.data.sections || [];
  if (!query) {
    return sections;
  }
  return sections.filter(function (section) {
    if (isSectionMatch(query, section)) {
      return true;
    }
    return getNestedElementsForSection(state, section.id).some(function (item) {
      return isElementMatch(query, item.element);
    });
  });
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

function renderLayerElement(sectionId, item, selection, query) {
  var element = item.element;
  var isActive = selection.sectionId === sectionId && selection.elementIndex === item.index;
  var label = element.label || (element.type === "section" ? "Section container" : "Element");
  var detail = item.isRoot ? "Container" : (element.type || "element");

  return [
    '<button type="button" class="builder-layer-child',
    isActive ? " is-active" : "",
    item.isRoot ? " is-root" : "",
    '" data-layer-element="', String(item.index), '" data-layer-section-id="', sectionId, '">',
    '<span class="builder-layer-child__rail" aria-hidden="true"></span>',
    '<span class="builder-layer-child__icon"><i class="bi ', getElementIcon(element.type), '"></i></span>',
    '<span class="builder-layer-child__copy">',
    "<small>", escapeHtml(detail), "</small>",
    "<strong>", highlightMatch(label, query), "</strong>",
    "</span>",
    "</button>",
  ].join("");
}

function renderLayer(section, index, selection, state) {
  var query = normalizeQuery(state.ui.layerSearchQuery);
  var nestedElements = getNestedElementsForSection(state, section.id);
  var isSectionQueryMatch = isSectionMatch(query, section);
  var visibleChildren = query && !isSectionQueryMatch
    ? nestedElements.filter(function (item) { return isElementMatch(query, item.element); })
    : nestedElements;
  var groupIds = selection && Array.isArray(selection.groupIds) ? selection.groupIds : [];
  var isActive = groupIds.indexOf(section.id) >= 0;
  var isPrimary = selection.sectionId === section.id;
  var visible = isSectionVisible(state, section.id);
  var locked = isSectionLocked(state, section.id);
  var collapsed = !query && isLayerCollapsed(state, section.id);
  var sectionLabel = section.title || section.eyebrow || getLayerTypeLabel(section);

  return [
    '<article class="builder-layer-item',
    isActive ? " is-active" : "",
    isPrimary ? " is-primary" : "",
    visible ? "" : " is-hidden",
    locked ? " is-locked" : "",
    collapsed ? " is-collapsed" : "",
    '" data-section-id="', section.id, '" draggable="true">',
    '<div class="builder-layer-item__tree">',
    visibleChildren.length
      ? '<button type="button" class="builder-layer-toggle' + (collapsed ? "" : " is-expanded") + '" data-layer-toggle="' + section.id + '" aria-label="' + (collapsed ? "Expand" : "Collapse") + '"><i class="bi bi-chevron-right"></i></button>'
      : '<span class="builder-layer-toggle builder-layer-toggle--ghost" aria-hidden="true"></span>',
    '<button type="button" class="builder-layer-item__main" data-layer-select="', section.id, '">',
    '<span class="builder-layer-item__lead">',
    '<span class="builder-layer-item__index">', String(index + 1).padStart(2, "0"), "</span>",
    '<span class="builder-layer-item__type"><i class="bi ', getLayerIcon(section.type), '"></i></span>',
    "</span>",
    '<span class="builder-layer-item__copy">',
    "<small>", highlightMatch(getLayerTypeLabel(section), query), "</small>",
    "<strong>", highlightMatch(sectionLabel, query), "</strong>",
    "</span>",
    '<span class="builder-layer-item__badges">',
    visibleChildren.length ? '<span class="builder-layer-item__badge"><i class="bi bi-diagram-3"></i> ' + visibleChildren.length + "</span>" : "",
    isPrimary ? '<span class="builder-layer-item__badge"><i class="bi bi-cursor-fill"></i> Active</span>' : "",
    locked ? '<span class="builder-layer-item__badge"><i class="bi bi-lock-fill"></i> Locked</span>' : "",
    visible ? "" : '<span class="builder-layer-item__badge"><i class="bi bi-eye-slash"></i> Hidden</span>',
    "</span>",
    "</button>",
    "</div>",
    '<div class="builder-layer-item__actions">',
    renderActionButton("visibility", visible ? "bi-eye" : "bi-eye-slash", visible ? "Hide on current device" : "Show on current device", !visible, false),
    renderActionButton("lock", locked ? "bi-unlock" : "bi-lock", locked ? "Unlock layer" : "Lock layer", locked, false),
    renderActionButton("duplicate", "bi-copy", "Duplicate layer", false, false),
    renderActionButton("delete", "bi-trash3", "Delete layer", false, true),
    "</div>",
    visibleChildren.length && !collapsed
      ? '<div class="builder-layer-children">' + visibleChildren.map(function (item) {
          return renderLayerElement(section.id, item, selection, query);
        }).join("") + "</div>"
      : "",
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
      if (dom.layerSearch) {
        dom.layerSearch.addEventListener("input", function () {
          store.actions.setLayerSearch(dom.layerSearch.value || "");
        });
      }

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

        var toggleButton = event.target.closest("[data-layer-toggle]");
        if (toggleButton) {
          store.actions.toggleLayerCollapse(toggleButton.getAttribute("data-layer-toggle") || "");
          return;
        }

        var elementButton = event.target.closest("[data-layer-element]");
        if (elementButton) {
          store.actions.setSelection(
            elementButton.getAttribute("data-layer-section-id") || "",
            parseInt(elementButton.getAttribute("data-layer-element") || "-1", 10)
          );
          return;
        }

        var button = event.target.closest("[data-layer-select]");
        if (!button) {
          return;
        }
        if (event.shiftKey) {
          store.actions.toggleSelectionGroup(button.getAttribute("data-layer-select") || "", -1);
        } else {
          store.actions.setSelection(button.getAttribute("data-layer-select") || "");
        }
      });

      dom.layerList.addEventListener("dragstart", function (event) {
        var card = event.target.closest("[data-section-id]");
        if (!card || event.target.closest("[data-layer-element]") || !event.dataTransfer) {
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
      var sections = getVisibleSections(state);
      var totalSections = (state.builderState.data.sections || []).length;
      var query = normalizeQuery(state.ui.layerSearchQuery);
      var totalNestedElements = sections.reduce(function (count, section) {
        var nestedElements = getNestedElementsForSection(state, section.id);
        if (!query) {
          return count + nestedElements.length;
        }
        return count + nestedElements.filter(function (item) {
          return isElementMatch(query, item.element);
        }).length;
      }, 0);

      if (dom.layerSummary) {
        if (!sections.length) {
          dom.layerSummary.textContent = "No layers match the current search.";
        } else if (sections.length === totalSections && !query) {
          dom.layerSummary.textContent = totalSections + " sections, " + totalNestedElements + " editable targets.";
        } else {
          dom.layerSummary.textContent = sections.length + " of " + totalSections + " sections shown, " + totalNestedElements + " matching targets.";
        }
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
