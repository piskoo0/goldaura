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

function createSectionFromPreviewLayer(layer, index) {
  return {
    id: String(layer && layer.sectionId ? layer.sectionId : ("section-" + Math.random().toString(36).slice(2, 10))),
    type: String(layer && layer.typeLabel ? layer.typeLabel : "section"),
    eyebrow: "",
    title: String(layer && layer.title ? layer.title : ("Section " + String(index + 1))),
    body: "",
    button_text: "",
    button_url: "",
    image_url: "",
    background_color: "",
    text_color: "",
    accent_color: "#d4af37",
    layout: "editorial",
    items: [],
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

function buildAiSection(kind) {
  var presets = {
    hero: {
      type: "hero_luxury",
      eyebrow: "Maison GOLD Aura",
      title: "A luminous digital flagship crafted for modern luxury.",
      body: "Present your collection with cinematic storytelling, couture typography, and an atmosphere that elevates every product.",
      button_text: "Discover the collection",
      button_url: "/boutique",
      accent_color: "#d4af37",
      layout: "editorial",
    },
    homepage: {
      type: "homepage_luxury",
      eyebrow: "Curated experience",
      title: "A complete homepage story designed for conversion and desire.",
      body: "From hero to newsletter, every section is structured to feel premium, editorial, and conversion-ready.",
      button_text: "Explore now",
      button_url: "/boutique",
      accent_color: "#d4af37",
      layout: "stack",
    },
    contact: {
      type: "contact_luxury",
      eyebrow: "Private concierge",
      title: "Invite clients into a white-glove conversation.",
      body: "Offer appointments, bespoke sourcing, and elevated service through a refined contact journey.",
      button_text: "Book a consultation",
      button_url: "/contact",
      accent_color: "#d4af37",
      layout: "split",
    },
    faq: {
      type: "faq_luxury",
      eyebrow: "Client care",
      title: "Answer every question with confidence and elegance.",
      body: "From shipping to personalization, reassure customers with concise and premium explanations.",
      button_text: "View full policy",
      button_url: "/faq",
      accent_color: "#d4af37",
      layout: "stack",
      items: [
        "Do you offer bespoke sourcing?",
        "Can I request private appointments?",
        "How does insured delivery work?",
      ],
    },
    newsletter: {
      type: "newsletter_luxury",
      eyebrow: "Private access",
      title: "Turn visitors into subscribers with editorial exclusivity.",
      body: "Offer early access, new drops, and private offers with an elegant opt-in experience.",
      button_text: "Join the list",
      button_url: "#newsletter",
      accent_color: "#d4af37",
      layout: "centered",
    },
    rewrite: {
      type: "copy_refresh",
      eyebrow: "Refined language",
      title: "Rewrite the current page in a more elevated brand voice.",
      body: "Sharper headlines, more persuasive body copy, and a cleaner luxury tone for every section.",
      button_text: "Review updates",
      button_url: "#",
      accent_color: "#d4af37",
      layout: "editorial",
    },
    seo: {
      type: "seo_refresh",
      eyebrow: "Search visibility",
      title: "Improve discoverability without losing the premium voice.",
      body: "Clarify headings, strengthen metadata language, and surface richer product-related keywords.",
      button_text: "Apply SEO updates",
      button_url: "#",
      accent_color: "#3b82f6",
      layout: "stack",
    },
    translate: {
      type: "translation_ready",
      eyebrow: "Localized luxury",
      title: "Prepare the page for an international audience.",
      body: "Reframe the experience in polished multilingual copy while preserving the brand atmosphere.",
      button_text: "Choose language",
      button_url: "#",
      accent_color: "#3b82f6",
      layout: "split",
    },
    marketing: {
      type: "marketing_copy",
      eyebrow: "Campaign ready",
      title: "Generate luxury marketing copy that feels editorial and persuasive.",
      body: "Craft launch headlines, campaign language, and positioning that increase desire at every scroll depth.",
      button_text: "Launch campaign",
      button_url: "#",
      accent_color: "#d4af37",
      layout: "editorial",
    },
    product: {
      type: "product_story",
      eyebrow: "Product storytelling",
      title: "Elevate product descriptions with detail, emotion, and status.",
      body: "Turn simple item copy into crafted narratives that support premium pricing and confidence.",
      button_text: "Use product copy",
      button_url: "#",
      accent_color: "#d4af37",
      layout: "split",
    },
  };
  var preset = presets[kind] || presets.hero;
  return {
    id: "section-" + Math.random().toString(36).slice(2, 10),
    type: preset.type,
    eyebrow: preset.eyebrow,
    title: preset.title,
    body: preset.body,
    button_text: preset.button_text,
    button_url: preset.button_url,
    image_url: "",
    background_color: "",
    text_color: "",
    accent_color: preset.accent_color,
    layout: preset.layout,
    items: preset.items || [],
  };
}

function createReusableComponent(section, label) {
  var source = cloneValue(section || {});
  return {
    id: "reusable-" + Math.random().toString(36).slice(2, 10),
    name: String(label || source.title || source.eyebrow || source.type || "Reusable section"),
    favorite: false,
    section: source,
    updatedAt: Date.now(),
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

    setAssetView: function setAssetView(view) {
      commit("ui:asset-view", function (draft) {
        draft.ui.currentAssetView = view === "list" ? "list" : "grid";
        return draft;
      });
    },

    setAssetSearch: function setAssetSearch(query) {
      commit("ui:asset-search", function (draft) {
        draft.ui.assetSearchQuery = query;
        return draft;
      });
    },

    toggleAssetSelection: function toggleAssetSelection(assetKey, additive) {
      commit("ui:asset-selection", function (draft) {
        if (!assetKey) {
          draft.ui.selectedAssetIds = [];
          return draft;
        }
        var selected = Array.isArray(draft.ui.selectedAssetIds) ? draft.ui.selectedAssetIds.slice() : [];
        var index = selected.indexOf(assetKey);
        if (!additive) {
          draft.ui.selectedAssetIds = [assetKey];
          return draft;
        }
        if (index >= 0) {
          selected.splice(index, 1);
        } else {
          selected.push(assetKey);
        }
        draft.ui.selectedAssetIds = selected;
        return draft;
      });
    },

    rememberRecentAsset: function rememberRecentAsset(assetKey) {
      commit("ui:asset-recent", function (draft) {
        if (!assetKey) {
          return draft;
        }
        var recent = Array.isArray(draft.ui.recentAssetIds) ? draft.ui.recentAssetIds.filter(function (item) {
          return item !== assetKey;
        }) : [];
        recent.unshift(assetKey);
        draft.ui.recentAssetIds = recent.slice(0, 12);
        return draft;
      });
    },

    setComponentSearch: function setComponentSearch(query) {
      commit("ui:component-search", function (draft) {
        draft.ui.componentSearchQuery = query;
        return draft;
      });
    },

    setLayerSearch: function setLayerSearch(query) {
      commit("ui:layer-search", function (draft) {
        draft.ui.layerSearchQuery = query;
        return draft;
      });
    },

    toggleLayerCollapse: function toggleLayerCollapse(sectionId) {
      commit("ui:layer-collapse", function (draft) {
        if (!sectionId) {
          return draft;
        }
        var collapsedIds = draft.ui.collapsedLayerIds || [];
        draft.ui.collapsedLayerIds = collapsedIds.indexOf(sectionId) >= 0
          ? collapsedIds.filter(function (id) { return id !== sectionId; })
          : collapsedIds.concat(sectionId);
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

    saveSelectionAsReusable: function saveSelectionAsReusable(name) {
      commit("data:save-reusable", function (draft) {
        var selection = draft.ui.selection || {};
        if (!selection.sectionId) {
          return draft;
        }
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          return draft;
        }
        var reusable = createReusableComponent(sections[sectionIndex], name);
        var existing = Array.isArray(draft.ui.reusableComponents) ? draft.ui.reusableComponents.slice() : [];
        existing.unshift(reusable);
        draft.ui.reusableComponents = existing.slice(0, 48);
        return draft;
      });
    },

    toggleReusableFavorite: function toggleReusableFavorite(reusableId) {
      commit("ui:reusable-favorite", function (draft) {
        if (!reusableId) {
          return draft;
        }
        var favorites = Array.isArray(draft.ui.favoriteReusableIds) ? draft.ui.favoriteReusableIds.slice() : [];
        var index = favorites.indexOf(reusableId);
        if (index >= 0) {
          favorites.splice(index, 1);
        } else {
          favorites.push(reusableId);
        }
        draft.ui.favoriteReusableIds = favorites;
        draft.ui.reusableComponents = (draft.ui.reusableComponents || []).map(function (item) {
          if (item.id === reusableId) {
            item.favorite = favorites.indexOf(reusableId) >= 0;
          }
          return item;
        });
        return draft;
      });
    },

    renameReusableComponent: function renameReusableComponent(reusableId, name) {
      commit("data:rename-reusable", function (draft) {
        draft.ui.reusableComponents = (draft.ui.reusableComponents || []).map(function (item) {
          if (item.id === reusableId) {
            item.name = String(name || item.name || "Reusable section");
            item.updatedAt = Date.now();
          }
          return item;
        });
        return draft;
      });
    },

    insertReusableComponent: function insertReusableComponent(reusableId, targetId, position) {
      commit("data:insert-reusable", function (draft) {
        var reusable = (draft.ui.reusableComponents || []).find(function (item) {
          return item.id === reusableId;
        });
        if (!reusable || !reusable.section) {
          return draft;
        }
        var section = cloneValue(reusable.section);
        section.id = "section-" + Math.random().toString(36).slice(2, 10);
        section.reusable_id = reusableId;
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
        draft.ui.selection = {
          sectionId: section.id,
          sectionIndex: findSectionIndex(sections, section.id),
          elementIndex: -1,
          groupIds: [section.id],
        };
        return draft;
      });
    },

    updateReusableInstances: function updateReusableInstances(reusableId) {
      commit("data:update-reusable-instances", function (draft) {
        var selection = draft.ui.selection || {};
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        var reusable = (draft.ui.reusableComponents || []).find(function (item) {
          return item.id === reusableId;
        });
        if (sectionIndex < 0 || !reusable) {
          return draft;
        }
        var sourceSection = cloneValue(sections[sectionIndex]);
        draft.ui.reusableComponents = (draft.ui.reusableComponents || []).map(function (item) {
          if (item.id === reusableId) {
            item.section = cloneValue(sourceSection);
            item.updatedAt = Date.now();
          }
          return item;
        });
        sections.forEach(function (section) {
          if (section.reusable_id === reusableId) {
            var nextSection = cloneValue(sourceSection);
            nextSection.id = section.id;
            nextSection.reusable_id = reusableId;
            Object.keys(section).forEach(function (key) {
              delete section[key];
            });
            Object.assign(section, nextSection);
          }
        });
        return draft;
      });
    },

    setFeedback: function setFeedback(message) {
      commit("ui:feedback", function (draft) {
        draft.ui.feedback = message;
        return draft;
      });
    },

    setCommandPaletteOpen: function setCommandPaletteOpen(isOpen) {
      commit("ui:command-palette", function (draft) {
        draft.ui.commandPaletteOpen = Boolean(isOpen);
        if (!isOpen) {
          draft.ui.commandSearchQuery = "";
        }
        return draft;
      });
    },

    setCommandSearch: function setCommandSearch(query) {
      commit("ui:command-search", function (draft) {
        draft.ui.commandSearchQuery = query;
        return draft;
      });
    },

    setQuickInsertOpen: function setQuickInsertOpen(isOpen) {
      commit("ui:quick-insert", function (draft) {
        draft.ui.quickInsertOpen = Boolean(isOpen);
        if (!isOpen) {
          draft.ui.quickInsertQuery = "";
        }
        return draft;
      });
    },

    setQuickInsertQuery: function setQuickInsertQuery(query) {
      commit("ui:quick-insert-query", function (draft) {
        draft.ui.quickInsertQuery = query;
        return draft;
      });
    },

    advanceOnboarding: function advanceOnboarding() {
      commit("ui:onboarding-next", function (draft) {
        draft.ui.onboardingStep = Math.min((draft.ui.onboardingStep || 0) + 1, 3);
        if (draft.ui.onboardingStep >= 3) {
          draft.ui.onboardingDismissed = true;
        }
        return draft;
      });
    },

    dismissOnboarding: function dismissOnboarding() {
      commit("ui:onboarding-dismiss", function (draft) {
        draft.ui.onboardingDismissed = true;
        return draft;
      });
    },

    toggleCanvasGrid: function toggleCanvasGrid() {
      commit("ui:canvas-grid", function (draft) {
        draft.ui.showCanvasGrid = !draft.ui.showCanvasGrid;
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
          groupIds: sectionIndex >= 0 ? [sectionId] : [],
        };
        return draft;
      });
    },

    toggleSelectionGroup: function toggleSelectionGroup(sectionId, elementIndex) {
      commit("ui:selection-group", function (draft) {
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, sectionId);
        if (sectionIndex < 0) {
          return draft;
        }
        var groupIds = Array.isArray(draft.ui.selection.groupIds) ? draft.ui.selection.groupIds.slice() : [];
        var existingIndex = groupIds.indexOf(sectionId);
        if (existingIndex >= 0 && groupIds.length > 1) {
          groupIds.splice(existingIndex, 1);
        } else if (existingIndex < 0) {
          groupIds.push(sectionId);
        }
        draft.ui.selection = {
          sectionId: sectionId,
          sectionIndex: sectionIndex,
          elementIndex: typeof elementIndex === "number" ? elementIndex : draft.ui.selection.elementIndex,
          groupIds: groupIds.length ? groupIds : [sectionId],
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
          groupIds: [],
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
        draft.ui.selectedAssetIds = [];
        return draft;
      });
    },

    syncSectionsFromPreview: function syncSectionsFromPreview(layers) {
      commit("data:sync-preview-sections", function (draft) {
        var existingSections = draft.builderState.data.sections || [];
        if (existingSections.length || !Array.isArray(layers) || !layers.length) {
          return draft;
        }
        draft.builderState.data.sections = layers.map(function (layer, index) {
          return createSectionFromPreviewLayer(layer, index);
        });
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
        draft.ui.selection = { sectionId: "", sectionIndex: -1, elementIndex: -1, groupIds: [] };
        draft.ui.lockedSectionIds = [];
        draft.ui.collapsedLayerIds = [];
        draft.ui.selectedAssetIds = [];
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
        var assetKey = asset.path || asset.url || "";
        if (assetKey) {
          var recent = Array.isArray(draft.ui.recentAssetIds) ? draft.ui.recentAssetIds.filter(function (item) {
            return item !== assetKey;
          }) : [];
          recent.unshift(assetKey);
          draft.ui.recentAssetIds = recent.slice(0, 12);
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
          draft.ui.selection.groupIds = [sectionId];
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
        draft.ui.selection.groupIds = [section.id];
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
        draft.ui.selection.groupIds = [section.id];
        return draft;
      });
    },

    insertAiSection: function insertAiSection(kind) {
      commit("data:ai-insert-section", function (draft) {
        if (kind === "rewrite" || kind === "seo" || kind === "translate" || kind === "marketing" || kind === "product") {
          var selectedId = draft.ui.selection && draft.ui.selection.sectionId;
          var selectedIndex = findSectionIndex(draft.builderState.data.sections || [], selectedId);
          var selectedSection = selectedIndex >= 0 ? draft.builderState.data.sections[selectedIndex] : null;
          if (selectedSection) {
            if (kind === "rewrite") {
              selectedSection.title = selectedSection.title ? (selectedSection.title + " refined for a more elevated first impression") : "A refined luxury statement for your brand";
              selectedSection.body = selectedSection.body ? (selectedSection.body + " Every sentence now reads with a more premium, editorial tone.") : "Luxury-led brand language designed to improve clarity, confidence, and conversion.";
            } else if (kind === "seo") {
              selectedSection.eyebrow = selectedSection.eyebrow || "Search-ready luxury";
              selectedSection.body = (selectedSection.body || "") + " Optimized for discoverability with stronger intent-rich language and clearer value signals.";
              draft.builderState.seo.seo_title = draft.builderState.seo.seo_title || (selectedSection.title || "Luxury experience | GOLD Aura");
              draft.builderState.seo.meta_description = draft.builderState.seo.meta_description || "Luxury website experience optimized for clarity, elegance, and search visibility.";
            } else if (kind === "translate") {
              selectedSection.body = (selectedSection.body || "") + " Disponible en francais, anglais, et arabe avec un ton premium conserve.";
            } else if (kind === "marketing") {
              selectedSection.title = selectedSection.title || "Campaign-ready luxury storytelling";
              selectedSection.body = (selectedSection.body || "") + " Designed as aspirational marketing copy with stronger desire, status, and urgency cues.";
              selectedSection.button_text = selectedSection.button_text || "Launch the story";
            } else if (kind === "product") {
              selectedSection.body = (selectedSection.body || "") + " Crafted product language now highlights materials, exclusivity, and emotional value.";
            }
            return draft;
          }
        }
        var section = buildAiSection(kind);
        var sections = draft.builderState.data.sections || [];
        var selection = draft.ui.selection || {};
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          sections.unshift(section);
          sectionIndex = 0;
        } else {
          sections.splice(sectionIndex + 1, 0, section);
          sectionIndex += 1;
        }
        draft.ui.selection = {
          sectionId: section.id,
          sectionIndex: sectionIndex,
          elementIndex: -1,
          groupIds: [section.id],
        };
        return draft;
      });
    },

    applyGlobalStyles: function applyGlobalStyles(config) {
      commit("data:apply-global-styles", function (draft) {
        var settings = config || {};
        var primary = settings.primaryColor || "#d4af37";
        var secondary = settings.secondaryColor || "#3b82f6";
        var fontFamily = settings.fontFamily || "'Playfair Display', serif";
        var buttonRadius = settings.buttonRadius || "999px";
        var shadow = settings.shadow || "0 20px 40px rgba(0,0,0,0.18)";
        var spacing = settings.spacing || "24px";

        (draft.builderState.data.sections || []).forEach(function (section) {
          section.accent_color = primary;
          if (!section.background_color) {
            section.background_color = "";
          }
        });

        (draft.builderState.data.elements || []).forEach(function (element) {
          element.styles = element.styles || { desktop: {}, tablet: {}, mobile: {} };
          ["desktop", "tablet", "mobile"].forEach(function (device) {
            element.styles[device] = element.styles[device] || {};
            if (element.type === "link") {
              element.styles[device].backgroundColor = primary;
              element.styles[device].borderRadius = buttonRadius;
              element.styles[device].boxShadow = shadow;
              element.styles[device].color = "#111111";
            }
            if (element.type === "text" || element.type === "link") {
              element.styles[device].fontFamily = fontFamily;
              element.styles[device].lineHeight = "1.5";
              element.styles[device].letterSpacing = "0.01em";
            }
            if (element.type === "section") {
              element.styles[device].gap = spacing;
            }
            if (!element.styles[device].color && element.type !== "link") {
              element.styles[device].color = secondary;
            }
          });
        });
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
        draft.ui.selection = { sectionId: "", sectionIndex: -1, elementIndex: -1, groupIds: [] };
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
        draft.ui.selection.groupIds = [copy.id];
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

    copySelectedSection: function copySelectedSection() {
      commit("ui:copy-section", function (draft) {
        var selection = draft.ui.selection;
        if (!selection.sectionId) {
          return draft;
        }
        var sections = draft.builderState.data.sections || [];
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          return draft;
        }
        draft.ui.copiedSection = cloneValue(sections[sectionIndex]);
        return draft;
      });
    },

    pasteCopiedSection: function pasteCopiedSection() {
      commit("data:paste-section", function (draft) {
        var copiedSection = draft.ui.copiedSection;
        if (!copiedSection) {
          return draft;
        }
        var sections = draft.builderState.data.sections || [];
        var newSection = cloneValue(copiedSection);
        newSection.id = "section-" + Math.random().toString(36).slice(2, 10);
        var selection = draft.ui.selection || {};
        var sectionIndex = findSectionIndex(sections, selection.sectionId);
        if (sectionIndex < 0) {
          sections.push(newSection);
          sectionIndex = sections.length - 1;
        } else {
          sections.splice(sectionIndex + 1, 0, newSection);
          sectionIndex += 1;
        }
        draft.ui.selection = {
          sectionId: newSection.id,
          sectionIndex: sectionIndex,
          elementIndex: -1,
          groupIds: [newSection.id],
        };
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
