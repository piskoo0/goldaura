function cloneValue(value) {
  return JSON.parse(JSON.stringify(value == null ? null : value));
}

function createHistorySnapshot(state) {
  return {
    data: cloneValue(state.builderState.data || {}),
    seo: cloneValue(state.builderState.seo || {}),
    selection: cloneValue(state.ui.selection || {}),
    lockedSectionIds: cloneValue(state.ui.lockedSectionIds || []),
  };
}

function findSectionIndex(sections, sectionId) {
  return sections.findIndex(function (section) {
    return section.id === sectionId;
  });
}

function getSelectionElementIndex(state) {
  return state.ui.selection && typeof state.ui.selection.elementIndex === "number"
    ? state.ui.selection.elementIndex
    : -1;
}

function buildSectionVisibilitySelector(sectionId) {
  return '[data-cms-section-id="' + sectionId + '"], [data-builder-section-id="' + sectionId + '"]';
}

function buildSectionVisibilityCandidates(sectionId) {
  return [
    buildSectionVisibilitySelector(sectionId),
    '[data-cms-section-id="' + sectionId + '"]',
    '[data-builder-section-id="' + sectionId + '"]',
  ];
}

function createEmptyElement(selector, label) {
  return {
    selector: selector,
    type: "section",
    label: label || "Section",
    content: {
      text: "",
      href: "",
      src: "",
      alt: "",
      placeholder: "",
    },
    styles: {
      desktop: {},
      tablet: {},
      mobile: {},
    },
  };
}

function buildSectionFromComponent(component) {
  var defaults = component && component.default_props ? component.default_props : {};
  var cta = defaults.cta && typeof defaults.cta === "object" ? defaults.cta : {};
  var title = defaults.headline || defaults.title || component.name || "Section";
  var body = defaults.subheadline || defaults.body || component.description || "";
  return {
    id: "section-" + Math.random().toString(36).slice(2, 10),
    type: String(component.key || "section"),
    eyebrow: String(defaults.eyebrow || component.category || ""),
    title: String(title || ""),
    body: String(body || ""),
    button_text: String(cta.label || defaults.button_label || ""),
    button_url: String(cta.url || ""),
    image_url: String(defaults.media || defaults.image_url || ""),
    background_color: String(defaults.background || ""),
    text_color: String(defaults.text_color || ""),
    accent_color: String(defaults.accent_color || "#d4af37"),
    layout: String(defaults.layout || "editorial"),
    items: Array.isArray(defaults.items) ? defaults.items.map(String) : [],
  };
}

export function createBuilderStore(initialState) {
  var state = cloneValue(initialState);
  var listeners = new Set();

  function notify(reason) {
    listeners.forEach(function (listener) {
      listener(state, reason);
    });
  }

  function commit(reason, updater) {
    state = updater(cloneValue(state));
    notify(reason);
    return state;
  }

  function seedHistory(reason) {
    commit(reason || "history:seed", function (draft) {
      draft.ui.history.stack = [createHistorySnapshot(draft)];
      draft.ui.history.index = 0;
      return draft;
    });
  }

  var actions = {
    seedHistory: seedHistory,

    pushHistorySnapshot: function pushHistorySnapshot() {
      commit("history:push", function (draft) {
        var snapshot = createHistorySnapshot(draft);
        var history = draft.ui.history;
        var current = history.stack[history.index];
        if (JSON.stringify(current) === JSON.stringify(snapshot)) {
          return draft;
        }
        history.stack = history.stack.slice(0, history.index + 1);
        history.stack.push(snapshot);
        history.index = history.stack.length - 1;
        return draft;
      });
    },

    undo: function undo() {
      commit("history:undo", function (draft) {
        var history = draft.ui.history;
        if (history.index <= 0) {
          return draft;
        }
        history.index -= 1;
        var snapshot = history.stack[history.index];
        draft.builderState.data = cloneValue(snapshot.data);
        draft.builderState.seo = cloneValue(snapshot.seo);
        draft.ui.selection = cloneValue(snapshot.selection);
        draft.ui.lockedSectionIds = cloneValue(snapshot.lockedSectionIds || []);
        return draft;
      });
    },

    redo: function redo() {
      commit("history:redo", function (draft) {
        var history = draft.ui.history;
        if (history.index >= history.stack.length - 1) {
          return draft;
        }
        history.index += 1;
        var snapshot = history.stack[history.index];
        draft.builderState.data = cloneValue(snapshot.data);
        draft.builderState.seo = cloneValue(snapshot.seo);
        draft.ui.selection = cloneValue(snapshot.selection);
        draft.ui.lockedSectionIds = cloneValue(snapshot.lockedSectionIds || []);
        return draft;
      });
    },

    jumpToHistory: function jumpToHistory(index) {
      commit("history:jump", function (draft) {
        var history = draft.ui.history;
        if (index < 0 || index >= history.stack.length || index === history.index) {
          return draft;
        }
        history.index = index;
        var snapshot = history.stack[index];
        draft.builderState.data = cloneValue(snapshot.data);
        draft.builderState.seo = cloneValue(snapshot.seo);
        draft.ui.selection = cloneValue(snapshot.selection);
        draft.ui.lockedSectionIds = cloneValue(snapshot.lockedSectionIds || []);
        return draft;
      });
    },

    setDevice: function setDevice(device) {
      commit("ui:device", function (draft) {
        draft.ui.currentDevice = device;
        return draft;
      });
    },

    setZoom: function setZoom(value) {
      commit("ui:zoom", function (draft) {
        draft.ui.currentZoom = value;
        return draft;
      });
    },

    setInspectorTab: function setInspectorTab(tab) {
      commit("ui:inspector-tab", function (draft) {
        draft.ui.currentInspectorTab = tab;
        return draft;
      });
    },

    setAssetFilter: function setAssetFilter(filter) {
      commit("ui:asset-filter", function (draft) {
        draft.ui.currentAssetFilter = filter;
        return draft;
      });
    },

    setAssetSearch: function setAssetSearch(query) {
      commit("ui:asset-search", function (draft) {
        draft.ui.assetSearchQuery = query;
        return draft;
      });
    },

    setComponentSearch: function setComponentSearch(query) {
      commit("ui:component-search", function (draft) {
        draft.ui.componentSearchQuery = query;
        return draft;
      });
    },

    setComponentCategory: function setComponentCategory(category) {
      commit("ui:component-category", function (draft) {
        draft.ui.currentComponentCategory = category || "all";
        return draft;
      });
    },

    toggleComponentFavorite: function toggleComponentFavorite(componentKey) {
      commit("ui:component-favorite", function (draft) {
        if (!componentKey) {
          return draft;
        }
        var favorites = draft.ui.favoriteComponents || [];
        draft.ui.favoriteComponents = favorites.indexOf(componentKey) >= 0
          ? favorites.filter(function (key) { return key !== componentKey; })
          : favorites.concat(componentKey);
        return draft;
      });
    },

    setFeedback: function setFeedback(message) {
      commit("ui:feedback", function (draft) {
        draft.ui.feedback = message;
        return draft;
      });
    },

    setPreviewLoading: function setPreviewLoading(isLoading) {
      commit("ui:preview-loading", function (draft) {
        draft.ui.previewLoading = Boolean(isLoading);
        return draft;
      });
    },

    setSelection: function setSelection(sectionId, elementIndex, preserveElementIndex) {
      commit("ui:selection", function (draft) {
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, sectionId);
        draft.ui.selection = {
          sectionId: sectionIndex >= 0 ? sectionId : "",
          sectionIndex: sectionIndex,
          elementIndex: preserveElementIndex ? draft.ui.selection.elementIndex : (typeof elementIndex === "number" ? elementIndex : -1),
        };
        return draft;
      });
    },

    clearSelection: function clearSelection() {
      commit("ui:selection-clear", function (draft) {
        draft.ui.selection = {
          sectionId: "",
          sectionIndex: -1,
          elementIndex: -1,
        };
        return draft;
      });
    },

    replacePages: function replacePages(pages) {
      commit("data:pages", function (draft) {
        draft.collections.pages = cloneValue(pages || []);
        return draft;
      });
    },

    replaceComponents: function replaceComponents(components) {
      commit("data:components", function (draft) {
        draft.collections.components = cloneValue(components || []);
        return draft;
      });
    },

    replaceAssets: function replaceAssets(assets) {
      commit("data:assets", function (draft) {
        draft.collections.assets = cloneValue(assets || []);
        return draft;
      });
    },

    loadPagePayload: function loadPagePayload(payload, options) {
      commit("data:page-payload", function (draft) {
        var nextState = payload && payload.state ? payload.state : payload;
        draft.builderState = cloneValue(nextState || draft.builderState);
        if (payload && Array.isArray(payload.pages)) {
          draft.collections.pages = cloneValue(payload.pages);
        }
        draft.ui.selection = { sectionId: "", sectionIndex: -1, elementIndex: -1 };
        draft.ui.lockedSectionIds = [];
        if (options && options.resetHistory) {
          draft.ui.history.stack = [createHistorySnapshot(draft)];
          draft.ui.history.index = 0;
        }
        return draft;
      });
    },

    updateSelectedSection: function updateSelectedSection(field, value) {
      commit("data:update-selected-section", function (draft) {
        var selection = draft.ui.selection;
        if (!selection.sectionId) {
          return draft;
        }
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          return draft;
        }
        sections[sectionIndex][field] = value;
        return draft;
      });
    },

    updateSelectedElementContent: function updateSelectedElementContent(field, value) {
      commit("data:update-selected-element-content", function (draft) {
        var index = getSelectionElementIndex(draft);
        var element = index >= 0 ? (draft.builderState.data.elements || [])[index] : null;
        if (!element) {
          return draft;
        }
        element.content = element.content || {};
        element.content[field] = value;
        return draft;
      });
    },

    updateSelectedElementStyle: function updateSelectedElementStyle(field, value, device) {
      commit("data:update-selected-element-style", function (draft) {
        var index = getSelectionElementIndex(draft);
        var element = index >= 0 ? (draft.builderState.data.elements || [])[index] : null;
        var targetDevice = device || draft.ui.currentDevice || "desktop";
        if (!element) {
          return draft;
        }
        element.styles = element.styles || {};
        element.styles[targetDevice] = element.styles[targetDevice] || {};
        if (value === "" || value == null) {
          delete element.styles[targetDevice][field];
        } else {
          element.styles[targetDevice][field] = value;
        }
        return draft;
      });
    },

    applyAssetToSelection: function applyAssetToSelection(assetPath) {
      commit("data:apply-asset", function (draft) {
        var asset = (draft.collections.assets || []).find(function (item) {
          return item.path === assetPath || item.url === assetPath;
        });
        var selection = draft.ui.selection || {};
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        var elementIndex = getSelectionElementIndex(draft);
        var element = elementIndex >= 0 ? (draft.builderState.data.elements || [])[elementIndex] : null;
        if (!asset) {
          return draft;
        }
        if (element && element.type === "image") {
          element.content = element.content || {};
          element.content.src = asset.url || asset.path || "";
          element.content.alt = asset.name || "";
          return draft;
        }
        if (sectionIndex >= 0) {
          sections[sectionIndex].image_url = asset.url || asset.path || "";
          return draft;
        }
        return draft;
      });
    },

    upsertElement: function upsertElement(element, sectionId) {
      commit("data:upsert-element", function (draft) {
        if (!element || !element.selector) {
          return draft;
        }
        var elements = draft.builderState.data.elements || [];
        var index = elements.findIndex(function (item) {
          return item.selector === element.selector;
        });
        if (index >= 0) {
          elements[index] = cloneValue(element);
          draft.ui.selection.elementIndex = index;
        } else {
          elements.push(cloneValue(element));
          draft.ui.selection.elementIndex = elements.length - 1;
        }
        if (sectionId) {
          draft.ui.selection.sectionId = sectionId;
          draft.ui.selection.sectionIndex = findSectionIndex(draft.builderState.data.sections || [], sectionId);
        }
        return draft;
      });
    },

    reorderSections: function reorderSections(sourceId, targetId, position) {
      commit("data:reorder-sections", function (draft) {
        var sections = draft.builderState.data.sections || [];
        var sourceIndex = findSectionIndex(sections, sourceId);
        var targetIndex = findSectionIndex(sections, targetId);
        if (sourceIndex < 0 || targetIndex < 0 || sourceIndex === targetIndex) {
          return draft;
        }
        var section = sections.splice(sourceIndex, 1)[0];
        var insertIndex = findSectionIndex(sections, targetId);
        if (position === "before") {
          sections.splice(insertIndex, 0, section);
        } else {
          sections.splice(insertIndex + 1, 0, section);
        }
        draft.ui.selection.sectionId = section.id;
        draft.ui.selection.sectionIndex = findSectionIndex(sections, section.id);
        return draft;
      });
    },

    insertSectionFromComponent: function insertSectionFromComponent(componentKey, targetId, position) {
      commit("data:insert-section", function (draft) {
        var component = (draft.collections.components || []).find(function (item) {
          return item.key === componentKey;
        });
        if (!component) {
          return draft;
        }
        var section = buildSectionFromComponent(component);
        var sections = draft.builderState.data.sections || [];
        if (!targetId || position === "append") {
          sections.push(section);
        } else {
          var targetIndex = findSectionIndex(sections, targetId);
          if (targetIndex < 0) {
            sections.push(section);
          } else {
            sections.splice(position === "before" ? targetIndex : targetIndex + 1, 0, section);
          }
        }
        draft.ui.selection.sectionId = section.id;
        draft.ui.selection.sectionIndex = findSectionIndex(sections, section.id);
        return draft;
      });
    },

    deleteSelectedSection: function deleteSelectedSection() {
      commit("data:delete-section", function (draft) {
        var selection = draft.ui.selection;
        if (!selection.sectionId) {
          return draft;
        }
        draft.builderState.data.sections = (draft.builderState.data.sections || []).filter(function (section) {
          return section.id !== selection.sectionId;
        });
        draft.ui.selection = { sectionId: "", sectionIndex: -1, elementIndex: -1 };
        return draft;
      });
    },

    duplicateSelectedSection: function duplicateSelectedSection() {
      commit("data:duplicate-section", function (draft) {
        var selection = draft.ui.selection;
        if (!selection.sectionId) {
          return draft;
        }
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          return draft;
        }
        var copy = cloneValue(sections[sectionIndex]);
        copy.id = "section-" + Math.random().toString(36).slice(2, 10);
        sections.splice(sectionIndex + 1, 0, copy);
        draft.ui.selection.sectionId = copy.id;
        draft.ui.selection.sectionIndex = sectionIndex + 1;
        return draft;
      });
    },

    moveSelection: function moveSelection(direction) {
      commit("data:move-selection", function (draft) {
        var selection = draft.ui.selection;
        if (!selection.sectionId) {
          return draft;
        }
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          return draft;
        }
        var offset = direction === "up" ? -1 : 1;
        var nextIndex = sectionIndex + offset;
        if (nextIndex < 0 || nextIndex >= sections.length) {
          return draft;
        }
        var temp = sections[sectionIndex];
        sections[sectionIndex] = sections[nextIndex];
        sections[nextIndex] = temp;
        draft.ui.selection.sectionIndex = nextIndex;
        return draft;
      });
    },

    toggleSectionVisibility: function toggleSectionVisibility(sectionId) {
      commit("data:toggle-section-visibility", function (draft) {
        if (!sectionId) {
          return draft;
        }
        var selectorCandidates = buildSectionVisibilityCandidates(sectionId);
        var elements = draft.builderState.data.elements || [];
        var elementIndex = elements.findIndex(function (element) {
          return selectorCandidates.indexOf(element.selector) >= 0;
        });
        if (elementIndex < 0) {
          elements.push(createEmptyElement(buildSectionVisibilitySelector(sectionId), "Section visibility"));
          elementIndex = elements.length - 1;
        }
        var currentDevice = draft.ui.currentDevice || "desktop";
        var element = elements[elementIndex];
        element.styles = element.styles || { desktop: {}, tablet: {}, mobile: {} };
        element.styles[currentDevice] = element.styles[currentDevice] || {};
        element.styles[currentDevice].display = element.styles[currentDevice].display === "none" ? "" : "none";
        return draft;
      });
    },

    toggleSectionLock: function toggleSectionLock(sectionId) {
      commit("ui:toggle-section-lock", function (draft) {
        if (!sectionId) {
          return draft;
        }
        var lockedSectionIds = draft.ui.lockedSectionIds || [];
        draft.ui.lockedSectionIds = lockedSectionIds.indexOf(sectionId) >= 0
          ? lockedSectionIds.filter(function (id) { return id !== sectionId; })
          : lockedSectionIds.concat(sectionId);
        return draft;
      });
    },
  };

  return {
    getState: function getState() {
      return state;
    },

    subscribe: function subscribe(listener) {
      listeners.add(listener);
      return function unsubscribe() {
        listeners.delete(listener);
      };
    },

    actions: actions,
  };
}
