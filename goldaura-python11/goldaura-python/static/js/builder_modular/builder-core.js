import { createBuilderStore } from "./builder-store.js";
import { mapBuilderDom } from "./builder-dom.js";
import { createBuilderApi } from "./builder-api.js";

function cloneValue(value) {
  return JSON.parse(JSON.stringify(value == null ? null : value));
}

function parseJsonScript(id, fallback) {
  var node = document.getElementById(id);
  if (!node) {
    return cloneValue(fallback);
  }
  try {
    return JSON.parse(node.textContent || "null");
  } catch (_error) {
    return cloneValue(fallback);
  }
}

function normalizeStyleMap(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  var normalized = {};
  Object.keys(input).forEach(function (key) {
    normalized[key] = String(input[key] || "");
  });
  return normalized;
}

function normalizeStyles(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    desktop: normalizeStyleMap(input.desktop),
    tablet: normalizeStyleMap(input.tablet),
    mobile: normalizeStyleMap(input.mobile),
  };
}

function normalizeContent(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    text: String(input.text || ""),
    href: String(input.href || ""),
    src: String(input.src || ""),
    alt: String(input.alt || ""),
    placeholder: String(input.placeholder || ""),
  };
}

function normalizeElement(raw) {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  var selector = String(raw.selector || "").trim();
  if (!selector) {
    return null;
  }
  return {
    selector: selector,
    type: String(raw.type || "text"),
    label: String(raw.label || selector),
    content: normalizeContent(raw.content),
    styles: normalizeStyles(raw.styles),
  };
}

function normalizeSection(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    id: String(input.id || "section-" + Math.random().toString(36).slice(2, 10)),
    type: String(input.type || "section"),
    eyebrow: String(input.eyebrow || ""),
    title: String(input.title || ""),
    body: String(input.body || ""),
    button_text: String(input.button_text || ""),
    button_url: String(input.button_url || ""),
    image_url: String(input.image_url || ""),
    background_color: String(input.background_color || ""),
    text_color: String(input.text_color || ""),
    accent_color: String(input.accent_color || ""),
    layout: String(input.layout || "editorial"),
    items: Array.isArray(input.items) ? input.items.map(String) : [],
  };
}

function normalizeData(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    elements: Array.isArray(input.elements) ? input.elements.map(normalizeElement).filter(Boolean) : [],
    sections: Array.isArray(input.sections) ? input.sections.map(normalizeSection) : [],
  };
}

function normalizeSeo(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    seo_title: String(input.seo_title || ""),
    meta_description: String(input.meta_description || ""),
    meta_keywords: String(input.meta_keywords || ""),
    og_image: String(input.og_image || ""),
    canonical_url: String(input.canonical_url || ""),
  };
}

function normalizeState(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    page: input.page || {},
    active_version: input.active_version || {},
    draft_version: input.draft_version || {},
    published_version: input.published_version || {},
    history: Array.isArray(input.history) ? input.history : [],
    data: normalizeData(input.data || {}),
    seo: normalizeSeo(input.seo || {}),
  };
}

function normalizeAsset(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    name: String(input.name || "Asset"),
    kind: String(input.kind || "image"),
    url: String(input.url || ""),
    path: String(input.path || ""),
  };
}

function normalizeComponent(raw) {
  var input = raw && typeof raw === "object" ? raw : {};
  return {
    key: String(input.key || ""),
    name: String(input.name || "Component"),
    category: String(input.category || "Custom"),
    icon: String(input.icon || "bi-square"),
    description: String(input.description || ""),
    editable_props: Array.isArray(input.editable_props) ? input.editable_props : [],
    default_props: input.default_props && typeof input.default_props === "object" ? input.default_props : {},
    supports_children: Boolean(input.supports_children),
  };
}

function buildInitialState(root) {
  return {
    config: {
      initialPage: root.dataset.initialPage || "",
      pagesApi: root.dataset.pagesApi || "",
      pageApiBase: root.dataset.pageApiBase || "",
      componentsApi: root.dataset.componentsApi || "",
      mediaApi: root.dataset.mediaApi || "",
      draftApiBase: root.dataset.draftApiBase || "",
      publishApiBase: root.dataset.publishApiBase || "",
    },
    collections: {
      pages: parseJsonScript("builder-initial-pages", []),
      components: parseJsonScript("builder-initial-components", []).map(normalizeComponent),
      assets: parseJsonScript("builder-initial-assets", []).map(normalizeAsset),
    },
    builderState: normalizeState(parseJsonScript("builder-initial-state", {})),
    ui: {
      currentDevice: "desktop",
      currentZoom: "1",
      currentInspectorTab: "content",
      currentAssetFilter: "all",
      currentAssetView: "grid",
      currentComponentCategory: "all",
      currentTemplateCategory: "all",
      layerSearchQuery: "",
      collapsedLayerIds: [],
      assetSearchQuery: "",
      selectedAssetIds: [],
      recentAssetIds: [],
      componentSearchQuery: "",
      favoriteComponents: [],
      reusableComponents: [],
      favoriteReusableIds: [],
      lockedSectionIds: [],
      showCanvasGrid: true,
      copiedSection: null,
      commandPaletteOpen: false,
      commandSearchQuery: "",
      quickInsertOpen: false,
      quickInsertQuery: "",
      onboardingStep: 0,
      onboardingDismissed: false,
      feedback: "Ready.",
      previewLoading: false,
      selection: {
        sectionId: "",
        sectionIndex: -1,
        elementIndex: -1,
        groupIds: [],
      },
      history: {
        stack: [],
        index: -1,
      },
    },
  };
}

export function createBuilderCore(root) {
  var initialState = buildInitialState(root);
  var store = createBuilderStore(initialState);
  store.actions.seedHistory("history:initial-seed");

  var dom = mapBuilderDom(root);
  var api = createBuilderApi(initialState.config);
  var modules = [];

  var core = {
    root: root,
    dom: dom,
    api: api,
    store: store,

    register: function register(moduleFactory) {
      modules.push(moduleFactory(core));
      return core;
    },

    mount: function mount() {
      modules.forEach(function (module) {
        if (module && typeof module.mount === "function") {
          module.mount();
        }
      });

      store.subscribe(function (state, reason) {
        modules.forEach(function (module) {
          if (module && typeof module.render === "function") {
            module.render(state, reason);
          }
        });
      });

      modules.forEach(function (module) {
        if (module && typeof module.render === "function") {
          module.render(store.getState(), "mount");
        }
      });

      return core;
    },
  };

  return core;
}
