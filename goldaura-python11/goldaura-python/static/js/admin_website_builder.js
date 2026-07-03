(function () {
  var root = document.querySelector("[data-builder-app]");
  if (!root) {
    return;
  }

  var builderShell = root.querySelector("[data-builder-shell]");
  var shellResizers = root.querySelectorAll("[data-builder-resizer]");
  var sidebarSections = root.querySelectorAll("[data-builder-sidebar-section]");
  var sidebarToggles = root.querySelectorAll("[data-builder-sidebar-toggle]");
  var pageList = root.querySelector("[data-builder-page-list]");
  var layerList = root.querySelector("[data-builder-layer-list]");
  var pageSelect = root.querySelector("[data-builder-page-select]");
  var assetList = root.querySelector("[data-builder-asset-list]");
  var componentList = root.querySelector("[data-builder-component-list]");
  var assetSearch = root.querySelector("[data-builder-asset-search]");
  var componentSearch = root.querySelector("[data-builder-component-search]");
  var assetUpload = root.querySelector("[data-builder-asset-upload]");
  var assetFilterButtons = root.querySelectorAll("[data-builder-asset-filter]");
  var assetFilterCounts = root.querySelectorAll("[data-builder-asset-filter-count]");
  var assetSummary = root.querySelector("[data-builder-asset-summary]");
  var activePageLabel = root.querySelector("[data-builder-active-page-label]");
  var layerSummary = root.querySelector("[data-builder-layer-summary]");
  var libraryTitle = root.querySelector("[data-builder-library-title]");
  var libraryDescription = root.querySelector("[data-builder-library-description]");
  var libraryCount = root.querySelector("[data-builder-library-count]");
  var libraryTabCounts = root.querySelectorAll("[data-builder-library-tab-count]");
  var previewViewport = root.querySelector("[data-builder-preview-viewport]");
  var previewAddress = root.querySelector("[data-builder-preview-address]");
  var previewSelectionStatus = root.querySelector("[data-builder-selection-status] span");
  var previewZoomSelect = root.querySelector("[data-builder-zoom-select]");
  var previewZoomButtons = root.querySelectorAll("[data-builder-zoom-value]");
  var previewRefreshButton = root.querySelector("[data-builder-refresh-preview]");
  var previewDeviceLabel = root.querySelector("[data-builder-preview-device-label]");
  var previewFrame = root.querySelector("[data-builder-preview-frame]");
  var previewDevice = root.querySelector("[data-builder-preview-device]");
  var previewSurface = root.querySelector("[data-builder-preview-surface]");
  var dropIndicator = root.querySelector("[data-builder-drop-indicator]");
  var previewOverlay = root.querySelector("[data-builder-preview-overlay]");
  var selectionToolbar = root.querySelector("[data-builder-selection-toolbar]");
  var dragGhost = document.querySelector("[data-builder-drag-ghost]");
  var previewLink = root.querySelector("[data-builder-preview-link]");
  var toolbarPageTitle = root.querySelector("[data-builder-toolbar-page-title]");
  var toolbarPageRoute = root.querySelector("[data-builder-toolbar-page-route]");
  var pageTitle = root.querySelector("[data-builder-page-title]");
  var pageRoute = root.querySelector("[data-builder-page-route]");
  var selectedLabel = root.querySelector("[data-builder-selected-label]");
  var selectedComponent = root.querySelector("[data-builder-selected-component]");
  var selectedSummary = root.querySelector("[data-builder-selected-summary]");
  var selectedHelp = root.querySelector("[data-builder-selected-help]");
  var inspectorDevice = root.querySelector("[data-builder-inspector-device]");
  var inspectorTabs = root.querySelectorAll("[data-builder-inspector-tab]");
  var inspectorPanes = root.querySelectorAll("[data-builder-inspector-pane]");
  var inspectorAccordionItems = root.querySelectorAll("[data-builder-inspector-accordion]");
  var contentControls = root.querySelector("[data-builder-content-controls]");
  var styleControls = root.querySelector("[data-builder-style-controls]");
  var mediaControls = root.querySelector("[data-builder-media-controls]");
  var spacingControls = root.querySelector("[data-builder-spacing-controls]");
  var typographyControls = root.querySelector("[data-builder-typography-controls]");
  var visibilityControls = root.querySelector("[data-builder-visibility-controls]");
  var animationControls = root.querySelector("[data-builder-animation-controls]");
  var advancedControls = root.querySelector("[data-builder-advanced-properties]");
  var historyList = root.querySelector("[data-builder-history-list]");
  var feedback = root.querySelector("[data-builder-feedback]");
  var selectionChip = root.querySelector("[data-builder-selection-chip] span");
  var layerCount = root.querySelector("[data-builder-layer-count]");
  var pageCount = root.querySelector("[data-builder-page-count]");
  var draftStatus = root.querySelector("[data-builder-draft-status]");
  var publishedStatus = root.querySelector("[data-builder-published-status]");
  var undoButton = root.querySelector("[data-builder-undo]");
  var redoButton = root.querySelector("[data-builder-redo]");
  var saveButton = root.querySelector("[data-builder-save]");
  var publishButton = root.querySelector("[data-builder-publish]");
  var publishWorkflowState = "Ready";
  var BUILDER_META_PREFIX = "__builder_meta__:";
  var BUILDER_REFERENCE_TYPE = "builder_reference";
  var BUILDER_HIDDEN_REFERENCE_TYPE = "builder_reference_hidden";
  var BUILDER_CUSTOM_HTML_TYPE = "custom_html";
  var EDITABLE_COMPONENT_LABELS = {
    section: "Section",
    hero: "Hero",
    gallery: "Gallery",
    product_grid: "Product Grid",
    newsletter: "Newsletter",
    footer: "Footer",
    header: "Header",
    contact: "Contact",
    faq: "FAQ",
    image: "Image",
    text: "Text",
    button: "Button"
  };
  var NON_EDITABLE_SELECTOR = [
    ".swiper",
    ".swiper-wrapper",
    ".swiper-slide",
    ".swiper-pagination",
    ".swiper-pagination-bullet",
    ".swiper-button-next",
    ".swiper-button-prev",
    ".splide",
    ".splide__track",
    ".splide__list",
    ".splide__slide",
    ".carousel",
    ".carousel-inner",
    ".carousel-item",
    ".carousel-control-prev",
    ".carousel-control-next",
    ".slick-slider",
    ".slick-list",
    ".slick-track",
    ".slick-slide",
    ".slider",
    ".slider-container",
    ".loading-spinner",
    ".spinner-circle",
    ".mobile-nav-overlay",
    ".ga-hero-video-container",
    ".ga-hero-video-blocker",
    ".ga-hero-marquee",
    ".ga-marquee-track",
    ".mobile-bottom-nav",
    ".mobile-bottom-nav__item",
    ".mobile-bottom-nav__center",
    ".user-dropdown",
    ".dropdown-item",
    ".dropdown-divider",
    "[aria-hidden='true']",
    "[hidden]"
  ].join(",");

  var pageApiBase = root.dataset.pageApiBase || "";
  var mediaApi = root.dataset.mediaApi || "";
  var draftApiBase = root.dataset.draftApiBase || "";
  var publishApiBase = root.dataset.publishApiBase || "";

  var pages = parseJsonNode("builder-initial-pages", []);
  var components = mergeComponentLibrary(parseJsonNode("builder-initial-components", []));
  var assets = normalizeAssetLibrary(parseJsonNode("builder-initial-assets", []));
  var filteredComponents = components.slice();
  var filteredAssets = assets.slice();
  var builderState = normalizeState(parseJsonNode("builder-initial-state", {}));

  var currentDevice = "desktop";
  var currentTab = "assets";
  var currentInspectorTab = "content";
  var currentAssetFilter = "all";
  var selectedSectionIndex = -1;
  var activeElementIndex = -1;
  var previewDocument = null;
  var previewLayers = [];
  var renderedLayers = [];
  var previewWindow = null;
  var currentZoom = "1";
  var draggedLayerId = "";
  var draggedSectionId = "";
  var draggedComponentKey = "";
  var dropTargetSectionId = "";
  var dropTargetPosition = "after";
  var dragGhostOffset = { x: 24, y: 18 };
  var historyStack = [];
  var historyIndex = -1;
  var frameLoadToken = 0;
  var pendingPreviewSelectionId = "";
  var pendingPreviewFeedback = "";
  var shellWidthConfig = {
    left: {
      cssVar: "--builder-left-width",
      storageKey: "goldaura-builder-left-width",
      defaultWidth: 280,
      min: 280,
      max: 280
    },
    right: {
      cssVar: "--builder-right-width",
      storageKey: "goldaura-builder-right-width",
      defaultWidth: 320,
      min: 300,
      max: 380
    }
  };
  var shellCenterMinWidth = 480;
  var shellGutterReserve = 48;

  initialize();

  function initialize() {
    restoreShellLayout();
    seedHistory();
    bindEvents();
    renderAll();
    loadPreview();
  }

  function parseJsonNode(id, fallback) {
    var node = document.getElementById(id);
    if (!node) {
      return cloneValue(fallback);
    }
    try {
      return JSON.parse(node.textContent || "null");
    } catch (error) {
      console.error("Failed to parse builder JSON for " + id + ".", error);
      return cloneValue(fallback);
    }
  }

  function cloneValue(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function normalizeState(raw) {
    var state = raw && typeof raw === "object" ? raw : {};
    return {
      page: state.page || {},
      active_version: state.active_version || {},
      draft_version: state.draft_version || {},
      published_version: state.published_version || {},
      data: normalizeData(state.data || {}),
      seo: normalizeSeo(state.seo || {}),
      history: Array.isArray(state.history) ? state.history : []
    };
  }

  function normalizeSeo(raw) {
    var seo = raw && typeof raw === "object" ? raw : {};
    return {
      seo_title: String(seo.seo_title || ""),
      meta_description: String(seo.meta_description || ""),
      meta_keywords: String(seo.meta_keywords || ""),
      og_image: String(seo.og_image || ""),
      canonical_url: String(seo.canonical_url || "")
    };
  }

  function normalizeData(raw) {
    var data = raw && typeof raw === "object" ? raw : {};
    return {
      elements: Array.isArray(data.elements) ? data.elements.map(normalizeElement).filter(Boolean) : [],
      sections: Array.isArray(data.sections) ? data.sections.map(normalizeSection).filter(Boolean) : []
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
      content: normalizeContent(raw.content || {}),
      styles: normalizeStyles(raw.styles || {})
    };
  }

  function normalizeContent(raw) {
    var content = raw && typeof raw === "object" ? raw : {};
    return {
      text: String(content.text || ""),
      href: String(content.href || ""),
      src: String(content.src || ""),
      alt: String(content.alt || ""),
      placeholder: String(content.placeholder || "")
    };
  }

  function normalizeStyles(raw) {
    var styles = raw && typeof raw === "object" ? raw : {};
    return {
      desktop: normalizeStyleMap(styles.desktop || {}),
      tablet: normalizeStyleMap(styles.tablet || {}),
      mobile: normalizeStyleMap(styles.mobile || {})
    };
  }

  function normalizeStyleMap(raw) {
    var map = raw && typeof raw === "object" ? raw : {};
    var normalized = {};
    Object.keys(map).forEach(function (key) {
      normalized[key] = String(map[key] || "");
    });
    return normalized;
  }

  function normalizeSection(raw) {
    if (!raw || typeof raw !== "object") {
      return null;
    }
    return {
      id: String(raw.id || ""),
      type: String(raw.type || "rich_text"),
      eyebrow: String(raw.eyebrow || ""),
      title: String(raw.title || ""),
      body: String(raw.body || ""),
      button_text: String(raw.button_text || ""),
      button_url: String(raw.button_url || ""),
      image_url: String(raw.image_url || ""),
      background_color: String(raw.background_color || ""),
      text_color: String(raw.text_color || ""),
      accent_color: String(raw.accent_color || ""),
      layout: String(raw.layout || "centered"),
      items: Array.isArray(raw.items) ? raw.items.slice() : []
    };
  }

  function bindEvents() {
    if (pageList) {
      pageList.addEventListener("click", function (event) {
        var button = event.target.closest(".builder-page-item");
        if (!button) {
          return;
        }
        var pageKey = button.getAttribute("data-page-key");
        if (!pageKey || pageKey === builderState.page.page_key) {
          return;
        }
        loadPage(pageKey);
      });
    }

    if (pageSelect) {
      pageSelect.addEventListener("change", function () {
        if (pageSelect.value && pageSelect.value !== builderState.page.page_key) {
          loadPage(pageSelect.value);
        }
      });
    }

    if (layerList) {
      layerList.addEventListener("click", function (event) {
        var button = event.target.closest(".builder-layer-item");
        if (!button) {
          return;
        }
        clearDragDropState();
        if (event.target.closest(".builder-layer-item__toggle")) {
          event.preventDefault();
          event.stopPropagation();
          toggleSectionVisibility(button.getAttribute("data-section-id") || "");
          return;
        }
        selectSectionById(button.getAttribute("data-section-id"), true);
      });
      layerList.addEventListener("dragstart", function (event) {
        var button = event.target.closest(".builder-layer-item");
        if (!button) {
          return;
        }
        draggedLayerId = button.getAttribute("data-section-id") || "";
        button.classList.add("is-dragging");
        if (event.dataTransfer) {
          event.dataTransfer.effectAllowed = "move";
          event.dataTransfer.setData("text/plain", draggedLayerId);
        }
      });
      layerList.addEventListener("dragover", function (event) {
        var button = event.target.closest(".builder-layer-item");
        if (!button || !draggedLayerId) {
          return;
        }
        event.preventDefault();
        button.classList.add("is-drop-target");
      });
      layerList.addEventListener("dragleave", function (event) {
        var button = event.target.closest(".builder-layer-item");
        if (button) {
          button.classList.remove("is-drop-target");
        }
      });
      layerList.addEventListener("drop", function (event) {
        var button = event.target.closest(".builder-layer-item");
        if (!button || !draggedLayerId) {
          return;
        }
        event.preventDefault();
        reorderLayerById(draggedLayerId, button.getAttribute("data-section-id") || "");
        draggedLayerId = "";
        clearLayerDragState();
      });
      layerList.addEventListener("dragend", function () {
        draggedLayerId = "";
        clearLayerDragState();
      });
    }

    Array.prototype.forEach.call(sidebarToggles, function (button) {
      button.addEventListener("click", function () {
        toggleSidebarSection(button.getAttribute("data-builder-sidebar-toggle"));
      });
    });

    Array.prototype.forEach.call(assetFilterButtons, function (button) {
      button.addEventListener("click", function () {
        setAssetFilter(button.getAttribute("data-builder-asset-filter") || "all");
      });
    });

    root.querySelectorAll("[data-builder-device]").forEach(function (button) {
      button.addEventListener("click", function () {
        setDevice(button.getAttribute("data-builder-device") || "desktop");
      });
    });

    root.querySelectorAll("[data-builder-library-tab]").forEach(function (button) {
      button.addEventListener("click", function () {
        setLibraryTab(button.getAttribute("data-builder-library-tab") || "assets");
      });
    });

    Array.prototype.forEach.call(inspectorTabs, function (button) {
      button.addEventListener("click", function () {
        setInspectorTab(button.getAttribute("data-builder-inspector-tab") || "content");
      });
    });

    Array.prototype.forEach.call(inspectorAccordionItems, function (item) {
      var toggle = item.querySelector(".builder-panel-card__accordion-toggle");
      if (!toggle) {
        return;
      }
      toggle.addEventListener("click", function () {
        toggleInspectorAccordion(item);
      });
    });

    if (assetSearch) {
      assetSearch.addEventListener("input", function () {
        filterAssets(assetSearch.value || "");
      });
    }

    if (componentSearch) {
      componentSearch.addEventListener("input", function () {
        filterComponents(componentSearch.value || "");
      });
    }

    if (componentList) {
      componentList.addEventListener("dragstart", handleComponentDragStart);
      componentList.addEventListener("dragend", handleLibraryDragEnd);
      componentList.addEventListener("pointerdown", syncGhostOffsetFromPointer, true);
    }

    if (assetUpload) {
      assetUpload.addEventListener("change", handleAssetUpload);
    }

    if (previewZoomSelect) {
      previewZoomSelect.addEventListener("change", function () {
        setPreviewZoom(previewZoomSelect.value || "1");
      });
    }

    Array.prototype.forEach.call(previewZoomButtons, function (button) {
      button.addEventListener("click", function () {
        setPreviewZoom(button.getAttribute("data-builder-zoom-value") || "1");
      });
    });

    if (selectionToolbar) {
      selectionToolbar.addEventListener("click", function (event) {
        var button = event.target.closest("[data-builder-selection-action]");
        if (!button) {
          return;
        }
        handleSelectionAction(button.getAttribute("data-builder-selection-action"));
      });
    }

    if (previewRefreshButton) {
      previewRefreshButton.addEventListener("click", function () {
        refreshPreview();
      });
    }

    if (undoButton) {
      undoButton.addEventListener("click", undoHistory);
    }

    if (redoButton) {
      redoButton.addEventListener("click", redoHistory);
    }

    if (saveButton) {
      saveButton.addEventListener("click", function () {
        persistState("draft");
      });
    }

    if (publishButton) {
      publishButton.addEventListener("click", function () {
        persistState("publish");
      });
    }

    if (previewSurface) {
      previewSurface.addEventListener("dragover", handleGlobalDragOver);
      previewSurface.addEventListener("drop", handleGlobalDrop);
    }

    document.addEventListener("dragover", handleGlobalDragOver);
    document.addEventListener("drop", handleGlobalDrop);
    document.addEventListener("dragend", clearDragDropState);
    document.addEventListener("pointermove", moveDragGhost);

    bindShellResizers();
    window.addEventListener("resize", handleShellViewportChange);
  }

  function bindShellResizers() {
    if (!builderShell || !shellResizers.length) {
      return;
    }

    Array.prototype.forEach.call(shellResizers, function (handle) {
      handle.addEventListener("pointerdown", function (event) {
        startShellResize(handle.getAttribute("data-builder-resizer"), event, handle);
      });
      handle.addEventListener("keydown", function (event) {
        resizeShellWithKeyboard(handle.getAttribute("data-builder-resizer"), event);
      });
    });
  }

  function restoreShellLayout() {
    Object.keys(shellWidthConfig).forEach(function (side) {
      var storedWidth = readStoredShellWidth(side);
      var fallback = shellWidthConfig[side].defaultWidth;
      applyShellWidth(side, clampShellWidth(side, storedWidth || fallback));
    });
    handleShellViewportChange();
  }

  function startShellResize(side, event, handle) {
    if (!side || !builderShell || window.matchMedia("(max-width: 1080px)").matches) {
      return;
    }

    var startX = event.clientX;
    var startWidth = getShellWidth(side);

    event.preventDefault();
    builderShell.classList.add("is-resizing");
    handle.classList.add("is-active");

    if (handle.setPointerCapture && event.pointerId != null) {
      handle.setPointerCapture(event.pointerId);
    }

    if (previewFrame) {
      previewFrame.style.pointerEvents = "none";
    }

    function onPointerMove(moveEvent) {
      var delta = moveEvent.clientX - startX;
      var nextWidth = side === "left" ? startWidth + delta : startWidth - delta;
      applyShellWidth(side, clampShellWidth(side, nextWidth));
    }

    function stopResize() {
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", stopResize);
      window.removeEventListener("pointercancel", stopResize);
      builderShell.classList.remove("is-resizing");
      handle.classList.remove("is-active");

      if (previewFrame) {
        previewFrame.style.pointerEvents = "";
      }

      storeShellWidth(side, getShellWidth(side));
    }

    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", stopResize);
    window.addEventListener("pointercancel", stopResize);
  }

  function resizeShellWithKeyboard(side, event) {
    if (!side || (event.key !== "ArrowLeft" && event.key !== "ArrowRight")) {
      return;
    }

    var delta = event.key === "ArrowRight" ? 16 : -16;
    var currentWidth = getShellWidth(side);
    var nextWidth = side === "left" ? currentWidth + delta : currentWidth - delta;

    event.preventDefault();
    applyShellWidth(side, clampShellWidth(side, nextWidth));
    storeShellWidth(side, getShellWidth(side));
  }

  function handleShellViewportChange() {
    if (!builderShell || window.matchMedia("(max-width: 1080px)").matches) {
      return;
    }

    Object.keys(shellWidthConfig).forEach(function (side) {
      applyShellWidth(side, clampShellWidth(side, getShellWidth(side)));
    });
  }

  function getShellWidth(side) {
    var config = shellWidthConfig[side];
    var rawValue = config ? parseFloat(getComputedStyle(root).getPropertyValue(config.cssVar)) : 0;
    return isNaN(rawValue) ? (config ? config.defaultWidth : 0) : rawValue;
  }

  function applyShellWidth(side, width) {
    var config = shellWidthConfig[side];
    if (!config) {
      return;
    }
    root.style.setProperty(config.cssVar, Math.round(width) + "px");
  }

  function clampShellWidth(side, width) {
    var config = shellWidthConfig[side];
    if (!config || !builderShell) {
      return width;
    }

    var otherSide = side === "left" ? "right" : "left";
    var shellWidth = builderShell.getBoundingClientRect().width || window.innerWidth;
    var otherWidth = getShellWidth(otherSide);
    var maxWidth = Math.min(config.max, shellWidth - otherWidth - shellCenterMinWidth - shellGutterReserve);

    if (maxWidth < config.min) {
      maxWidth = config.min;
    }

    return Math.max(config.min, Math.min(maxWidth, width));
  }

  function readStoredShellWidth(side) {
    var config = shellWidthConfig[side];
    if (!config) {
      return null;
    }

    try {
      var rawValue = window.localStorage.getItem(config.storageKey);
      var parsed = parseFloat(rawValue);
      return isNaN(parsed) ? null : parsed;
    } catch (error) {
      return null;
    }
  }

  function storeShellWidth(side, width) {
    var config = shellWidthConfig[side];
    if (!config) {
      return;
    }

    try {
      window.localStorage.setItem(config.storageKey, String(Math.round(width)));
    } catch (error) {
      return;
    }
  }

  function renderAll() {
    renderPageMeta();
    renderPages();
    renderPageSelect();
    renderLayers();
    renderAssets();
    renderComponents();
    renderInspector();
    renderHistory();
    renderHistoryButtons();
  }

  function renderPageMeta() {
    var page = builderState.page || {};
    if (toolbarPageTitle) {
      toolbarPageTitle.textContent = page.display_title || page.title || "Website Builder";
    }
    if (toolbarPageRoute) {
      toolbarPageRoute.textContent = page.rule || "";
    }
    if (pageTitle) {
      pageTitle.textContent = page.display_title || page.title || "Website Builder";
    }
    if (pageRoute) {
      pageRoute.textContent = page.rule || "";
    }
    if (activePageLabel) {
      activePageLabel.textContent = page.display_title || page.title ? "Editing " + (page.display_title || page.title) + "." : "Choose which live page you want to edit.";
    }
    if (previewLink) {
      var href = page.preview_url || "#";
      previewLink.href = href;
      previewLink.classList.toggle("is-disabled", !page.preview_url);
      previewLink.setAttribute("aria-disabled", page.preview_url ? "false" : "true");
    }
    if (previewAddress) {
      previewAddress.textContent = page.preview_url || "Live preview unavailable";
    }
    if (pageCount) {
      pageCount.textContent = String(pages.length);
    }
    if (draftStatus) {
      draftStatus.textContent = builderState.draft_version && builderState.draft_version.version_number ? "v" + builderState.draft_version.version_number : "None";
      draftStatus.dataset.workflowState = builderState.draft_version && builderState.draft_version.version_number ? "saved" : "empty";
    }
    if (publishedStatus) {
      publishedStatus.textContent = builderState.published_version && builderState.published_version.version_number ? "v" + builderState.published_version.version_number : "Live only";
      publishedStatus.dataset.workflowState = builderState.published_version && builderState.published_version.version_number ? "published" : "live";
    }
  }

  function renderPages() {
    if (!pageList) {
      return;
    }
    if (!pages.length) {
      pageList.innerHTML = emptyCard("No pages", "No storefront pages are registered yet.");
      return;
    }
    pageList.innerHTML = pages.map(function (page) {
      var activePageKey = builderState && builderState.page ? builderState.page.page_key : "";
      var isActive = page.page_key === activePageKey;
      var badgeMeta = getPageBadgeMeta(page);
      return [
        '<button type="button" class="builder-page-item' + (isActive ? " is-active" : "") + '" data-page-key="' + escapeAttribute(page.page_key) + '" aria-label="Open ' + escapeAttribute(page.title || "Storefront page") + '"' + (isActive ? ' aria-current="page"' : "") + ">",
        '<span class="builder-page-item__indicator" aria-hidden="true"></span>',
        '<div class="builder-page-item__icon"><i class="' + escapeAttribute(getPageIcon(page)) + '"></i></div>',
        '<div class="builder-page-item__copy"><small>Page ' + escapeHtml(String(pages.indexOf(page) + 1).padStart(2, "0")) + '</small><strong>' + escapeHtml(page.title) + "</strong><span>" + escapeHtml(getPageDetail(page)) + "</span></div>",
        '<span class="builder-page-item__badge builder-page-item__badge--' + escapeAttribute(badgeMeta.kind) + '">' + escapeHtml(badgeMeta.label) + "</span>",
        '<span class="builder-page-item__arrow" aria-hidden="true"><i class="bi bi-chevron-right"></i></span>',
        "</button>"
      ].join("");
    }).join("");
  }

  function getPageIcon(page) {
    if (page && page.icon) {
      return page.icon;
    }
    var key = String(page && page.page_key ? page.page_key : "").toLowerCase();
    var title = String(page && page.title ? page.title : "").toLowerCase();
    var value = key + " " + title;
    if (value.indexOf("home") >= 0) {
      return "bi-house-door";
    }
    if (value.indexOf("boutique") >= 0 || value.indexOf("shop") >= 0) {
      return "bi-bag-heart";
    }
    if (value.indexOf("about") >= 0) {
      return "bi-gem";
    }
    if (value.indexOf("collection") >= 0) {
      return "bi-grid-1x2";
    }
    if (value.indexOf("contact") >= 0) {
      return "bi-chat-dots";
    }
    if (value.indexOf("product") >= 0) {
      return "bi-box-seam";
    }
    if (value.indexOf("cart") >= 0) {
      return "bi-cart3";
    }
    if (value.indexOf("checkout") >= 0) {
      return "bi-credit-card";
    }
    if (value.indexOf("profile") >= 0 || value.indexOf("account") >= 0) {
      return "bi-person-circle";
    }
    return "bi-layout-text-window";
  }

  function getPageDetail(page) {
    if (!page) {
      return "Live storefront page";
    }
    if (page.rule) {
      return page.rule;
    }
    if (page.preview_url) {
      return page.preview_url;
    }
    return "Live storefront page";
  }

  function getPageBadgeMeta(page) {
    if (page && page.has_draft) {
      return { kind: "draft", label: "Draft v" + (page.latest_draft_version || "") };
    }
    if (page && page.latest_published_version) {
      return { kind: "published", label: "Published v" + page.latest_published_version };
    }
    return { kind: "live", label: "Live" };
  }

  function renderPageSelect() {
    if (!pageSelect) {
      return;
    }
    pageSelect.innerHTML = pages.map(function (page) {
      return '<option value="' + escapeAttribute(page.page_key) + '"' + (page.page_key === builderState.page.page_key ? " selected" : "") + ">" + escapeHtml(page.title) + "</option>";
    }).join("");
  }

  function renderLayers() {
    if (!layerList) {
      return;
    }
    previewLayers = collectPreviewLayers();
    renderedLayers = buildRenderableLayers(previewLayers);
    if (layerCount) {
      layerCount.textContent = String(renderedLayers.length);
    }
    if (layerSummary) {
      layerSummary.textContent = renderedLayers.length
        ? renderedLayers.length + " live section" + (renderedLayers.length === 1 ? "" : "s") + " detected on this page."
        : "Preview sections will appear here.";
    }
    if (!renderedLayers.length) {
      layerList.innerHTML = emptyCard("Preview loading", "The live page structure will appear here as soon as the preview is ready.");
      return;
    }
    layerList.innerHTML = renderedLayers.map(function (layer, index) {
      var isActive = layer.sectionId === getSelectedSectionId();
      var isVisible = isSectionVisible(layer.sectionId);
      var layerLabel = getLayerDisplayLabel(layer, index);
      return [
        '<button type="button" class="builder-layer-item' + (isActive ? " is-active" : "") + (isVisible ? "" : " is-hidden") + '" data-section-id="' + escapeAttribute(layer.sectionId) + '" data-layer-hidden="' + escapeAttribute(isVisible ? "false" : "true") + '" draggable="' + escapeAttribute(layer.node ? "true" : "false") + '" aria-label="Select ' + escapeAttribute(layer.title || "layer") + '" style="--layer-depth:' + escapeAttribute(String(layer.depth || 0)) + ';--layer-indent:' + escapeAttribute(String((layer.depth || 0) * 14)) + 'px;">',
        '<span class="builder-layer-item__toggle' + (isVisible ? "" : " is-hidden") + '" aria-label="' + escapeAttribute(isVisible ? "Layer visible" : "Layer hidden") + '" title="' + escapeAttribute(isVisible ? "Visible" : "Hidden") + '"><i class="bi ' + (isVisible ? 'bi-eye' : 'bi-eye-slash') + '"></i></span>',
        '<span class="builder-layer-item__handle" aria-hidden="true"><i class="bi bi-grip-vertical"></i></span>',
        '<span class="builder-layer-item__icon"><i class="' + escapeAttribute(layer.icon) + '"></i></span>',
        '<span class="builder-layer-item__copy"><small>' + escapeHtml(layerLabel) + '</small><strong>' + escapeHtml(layer.title) + "</strong></span>",
        '<span class="builder-layer-item__index">' + escapeHtml(String(index + 1).padStart(2, "0")) + "</span>",
        "</button>"
      ].join("");
    }).join("");
  }

  function buildRenderableLayers(visibleLayers) {
    var layers = Array.isArray(visibleLayers) ? visibleLayers.slice() : [];
    var indexedLayers = {};
    var used = {};
    layers.forEach(function (layer) {
      indexedLayers[layer.sectionId] = layer;
    });
    var ordered = [];

    builderState.data.sections.forEach(function (record, index) {
      if (!record || !record.id || used[record.id]) {
        return;
      }
      if (indexedLayers[record.id]) {
        ordered.push(indexedLayers[record.id]);
        used[record.id] = true;
        return;
      }
      if (!isSectionVisible(record.id)) {
        ordered.push(createHiddenLayerPlaceholder(record, index));
        used[record.id] = true;
      }
    });

    layers.forEach(function (layer) {
      if (!used[layer.sectionId]) {
        ordered.push(layer);
        used[layer.sectionId] = true;
      }
    });

    return ordered;
  }

  function createHiddenLayerPlaceholder(record, index) {
    var type = String(record.type || "section");
    return {
      sectionId: record.id,
      title: record.title || record.eyebrow || "Hidden section",
      selector: '[data-cms-section-id="' + record.id + '"]',
      icon: getLayerIconFromType(type),
      typeLabel: capitalize(type.replace(/[_-]+/g, " ")) + " hidden",
      depth: 0,
      node: null,
      hidden: true,
      index: index
    };
  }

  function getLayerIconFromType(type) {
    var text = String(type || "").toLowerCase();
    if (text.indexOf("hero") !== -1 || text.indexOf("banner") !== -1) {
      return "bi-stars";
    }
    if (text.indexOf("nav") !== -1 || text.indexOf("header") !== -1) {
      return "bi-layout-text-sidebar";
    }
    if (text.indexOf("footer") !== -1) {
      return "bi-layout-text-window-reverse";
    }
    if (text.indexOf("faq") !== -1) {
      return "bi-question-circle";
    }
    if (text.indexOf("gallery") !== -1 || text.indexOf("image") !== -1) {
      return "bi-images";
    }
    if (text.indexOf("video") !== -1) {
      return "bi-play-btn";
    }
    if (text.indexOf("newsletter") !== -1) {
      return "bi-envelope-heart";
    }
    if (text.indexOf("collection") !== -1 || text.indexOf("product") !== -1 || text.indexOf("commerce") !== -1) {
      return "bi-grid-3x3-gap";
    }
    return "bi-square";
  }

  function getLayerDisplayLabel(layer, index) {
    if (!layer) {
      return "Section " + String(index + 1);
    }
    if (layer.typeLabel) {
      return layer.typeLabel;
    }
    if (layer.selector) {
      return layer.selector.replace(/^main\s*/, "").replace(/^[> ]+/, "") || "Page section";
    }
    return "Page section";
  }

  function renderAssets() {
    if (!assetList) {
      return;
    }
    updateLibraryCounts();
    if (assetSummary) {
      assetSummary.textContent = filteredAssets.length + " " + (filteredAssets.length === 1 ? "asset" : "assets") + " available";
    }
    if (!filteredAssets.length) {
      assetList.innerHTML = emptyCard("No assets found", "Try another search or upload media to this storefront.");
      return;
    }
    assetList.innerHTML = filteredAssets.map(function (asset) {
      var thumb = renderAssetThumb(asset);
      var kind = capitalize(asset.kind || "media");
      return [
        '<article class="builder-asset-card">',
        '<div class="builder-asset-card__thumb">' + thumb + "</div>",
        '<div class="builder-asset-card__copy">' +
          '<small class="builder-asset-card__eyebrow">' + escapeHtml(kind) + '</small>' +
          '<strong>' + escapeHtml(asset.name) + '</strong>' +
          '<span>Luxury-ready media for hero scenes, commerce grids, and editorial storytelling.</span>' +
          '<div class="builder-asset-card__meta">' +
            '<span class="builder-asset-card__type">' + escapeHtml(kind) + '</span>' +
            '<a href="' + escapeAttribute(asset.url || "#") + '" target="_blank" rel="noopener" class="builder-asset-card__action">Open</a>' +
          '</div>' +
        '</div>',
        "</article>"
      ].join("");
    }).join("");
  }

  function renderComponents() {
    if (!componentList) {
      return;
    }
    updateLibraryCounts();
    if (!filteredComponents.length) {
      componentList.innerHTML = emptyCard("No components found", "Try another search to browse the existing component library.");
      return;
    }
    componentList.innerHTML = filteredComponents.map(function (component) {
      var category = component.category || "Section";
      return [
        '<article class="builder-component-card" draggable="true" data-component-key="' + escapeAttribute(component.key || normalizeComponentKey(component.name)) + '" aria-grabbed="false">',
        '<div class="builder-component-card__icon"><i class="' + escapeAttribute(component.icon || getComponentIcon(component)) + '"></i></div>',
        '<div class="builder-component-card__copy"><span class="builder-component-card__eyebrow">' + escapeHtml(category) + '</span><strong>' + escapeHtml(component.name || "Component") + "</strong><p>" + escapeHtml(component.description || "Reusable storefront block.") + '</p><div class="builder-component-card__meta"><span class="builder-component-card__tag">' + escapeHtml(category) + '</span><span class="builder-component-card__action">Ready</span></div></div>',
        "</article>"
      ].join("");
    }).join("");
  }

  function renderAssetThumb(asset) {
    if (asset.kind === "image" || asset.kind === "svg") {
      return '<img src="' + escapeAttribute(asset.url) + '" alt="' + escapeAttribute(asset.name) + '">';
    }
    if (asset.kind === "icon") {
      return '<div class="builder-asset-card__video builder-asset-card__video--icon"><i class="bi bi-stars"></i></div>';
    }
    return '<div class="builder-asset-card__video"><i class="bi bi-play-circle"></i></div>';
  }

  function getComponentIcon(component) {
    var text = ((component && component.name ? component.name : "") + " " + (component && component.category ? component.category : "") + " " + (component && component.description ? component.description : "")).toLowerCase();
    if (text.indexOf("hero") !== -1 || text.indexOf("banner") !== -1) {
      return "bi-stars";
    }
    if (text.indexOf("gallery") !== -1 || text.indexOf("image") !== -1) {
      return "bi-images";
    }
    if (text.indexOf("product") !== -1 || text.indexOf("collection") !== -1 || text.indexOf("shop") !== -1) {
      return "bi-grid-3x3-gap";
    }
    if (text.indexOf("faq") !== -1 || text.indexOf("accordion") !== -1) {
      return "bi-question-circle";
    }
    if (text.indexOf("newsletter") !== -1 || text.indexOf("email") !== -1) {
      return "bi-envelope-heart";
    }
    if (text.indexOf("testimonial") !== -1) {
      return "bi-chat-quote";
    }
    if (text.indexOf("footer") !== -1) {
      return "bi-layout-text-window-reverse";
    }
    if (text.indexOf("contact") !== -1 || text.indexOf("form") !== -1) {
      return "bi-chat-dots";
    }
    if (text.indexOf("video") !== -1) {
      return "bi-play-btn";
    }
    if (text.indexOf("text") !== -1 || text.indexOf("rich") !== -1) {
      return "bi-type";
    }
    return "bi-square";
  }

  function bindPreviewSurface() {
    if (!previewViewport || !previewDevice) {
      return;
    }
    if (previewSurface) {
      previewSurface.hidden = false;
    }
  }

  function syncGhostOffsetFromPointer(event) {
    if (!event) {
      return;
    }
    dragGhostOffset = {
      x: Math.max(16, event.offsetX || 24),
      y: Math.max(16, event.offsetY || 18)
    };
  }

  function handleComponentDragStart(event) {
    var card = event.target.closest(".builder-component-card");
    if (!card) {
      return;
    }
    var componentKey = card.getAttribute("data-component-key");
    if (!componentKey) {
      return;
    }
    draggedComponentKey = componentKey;
    draggedSectionId = "";
    card.setAttribute("aria-grabbed", "true");
    updateDragGhost(card.querySelector("strong") ? card.querySelector("strong").textContent : "Component");
    if (event.dataTransfer) {
      event.dataTransfer.effectAllowed = "copyMove";
      event.dataTransfer.setData("text/plain", componentKey);
    }
    root.classList.add("is-builder-dragging");
    setFeedback("Drag the component into the live preview.");
  }

  function handleLibraryDragEnd(event) {
    var card = event.target.closest(".builder-component-card");
    if (card) {
      card.setAttribute("aria-grabbed", "false");
    }
    clearDragDropState();
  }

  function handlePreviewSectionDragStart(event, layer) {
    if (!layer || !layer.sectionId) {
      return;
    }
    draggedSectionId = layer.sectionId;
    draggedComponentKey = "";
    updateDragGhost(layer.title || "Section");
    if (event.dataTransfer) {
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", layer.sectionId);
    }
    root.classList.add("is-builder-dragging");
    setFeedback("Move the section to a new position in the preview.");
  }

  function handleGlobalDragOver(event) {
    if (!draggedComponentKey && !draggedSectionId) {
      return;
    }
    if (!previewFrame) {
      return;
    }
    moveDragGhost(event);
    var point = getEventClientPosition(event);
    var target = point ? resolveDropTarget(point.x, point.y) : null;
    if (!target) {
      dropTargetSectionId = "";
      dropTargetPosition = "after";
      hideDropIndicator();
      clearPreviewDropTargets();
      return;
    }
    event.preventDefault();
    if (event.dataTransfer) {
      event.dataTransfer.dropEffect = draggedComponentKey ? "copy" : "move";
    }
    dropTargetSectionId = target.layer ? target.layer.sectionId : "";
    dropTargetPosition = target.position;
    showDropIndicator(target.rect, target.position);
    if (target.layer) {
      markDropTarget(target.layer.sectionId);
    } else {
      clearPreviewDropTargets();
    }
  }

  function handleGlobalDrop(event) {
    if (!draggedComponentKey && !draggedSectionId) {
      return;
    }
    event.preventDefault();
    var point = getEventClientPosition(event);
    var target = point ? resolveDropTarget(point.x, point.y) : null;
    var targetLayer = target ? target.layer : (dropTargetSectionId ? previewLayers.find(function (layer) { return layer.sectionId === dropTargetSectionId; }) : null);
    var targetPosition = target ? target.position : (dropTargetPosition || "after");
    if (!targetLayer && !draggedComponentKey) {
      clearDragDropState();
      return;
    }
    if (draggedComponentKey) {
      insertComponentIntoPreview(draggedComponentKey, targetLayer, targetPosition);
      return;
    }
    if (draggedSectionId) {
      moveSectionByDrop(draggedSectionId, targetLayer.sectionId, targetPosition);
      return;
    }
  }

  function moveDragGhost(event) {
    if (!dragGhost || dragGhost.hidden || !event) {
      return;
    }
    var point = getEventClientPosition(event);
    if (!point) {
      return;
    }
    dragGhost.style.transform = "translate(" + Math.round(point.x + dragGhostOffset.x) + "px, " + Math.round(point.y + dragGhostOffset.y) + "px)";
  }

  function updateDragGhost(label) {
    if (!dragGhost) {
      return;
    }
    dragGhost.textContent = label || "Component";
    dragGhost.hidden = false;
  }

  function clearDragDropState() {
    draggedComponentKey = "";
    draggedSectionId = "";
    dropTargetSectionId = "";
    dropTargetPosition = "after";
    root.classList.remove("is-builder-dragging");
    hideDropIndicator();
    clearPreviewDropTargets();
    if (dragGhost) {
      dragGhost.hidden = true;
      dragGhost.textContent = "";
    }
    Array.prototype.forEach.call(root.querySelectorAll(".builder-component-card[aria-grabbed='true']"), function (card) {
      card.setAttribute("aria-grabbed", "false");
    });
  }

  function getLayerFromPoint(clientX, clientY) {
    if (!previewLayers.length) {
      return null;
    }
    for (var index = 0; index < previewLayers.length; index += 1) {
      var rect = getLayerViewportRect(previewLayers[index]);
      if (!rect) {
        continue;
      }
      if (clientX >= rect.left && clientX <= rect.right && clientY >= rect.top && clientY <= rect.bottom) {
        return previewLayers[index];
      }
    }
    return null;
  }

  function getEventClientPosition(event) {
    if (!event) {
      return null;
    }
    var clientX = typeof event.clientX === "number" ? event.clientX : 0;
    var clientY = typeof event.clientY === "number" ? event.clientY : 0;
    var ownerDocument = event.target && event.target.ownerDocument ? event.target.ownerDocument : null;
    if (ownerDocument && previewDocument && ownerDocument === previewDocument && previewFrame) {
      var frameRect = previewFrame.getBoundingClientRect();
      clientX += frameRect.left;
      clientY += frameRect.top;
    }
    return { x: clientX, y: clientY };
  }

  function isPointInsidePreview(clientX, clientY) {
    var rect = previewSurface
      ? previewSurface.getBoundingClientRect()
      : (previewViewport ? previewViewport.getBoundingClientRect() : null);
    if (!rect) {
      return false;
    }
    return clientX >= rect.left && clientX <= rect.right && clientY >= rect.top && clientY <= rect.bottom;
  }

  function resolveDropTarget(clientX, clientY) {
    if (!isPointInsidePreview(clientX, clientY)) {
      return null;
    }

    if (!previewLayers.length) {
      return {
        layer: null,
        rect: getPreviewCanvasRect(),
        position: "after"
      };
    }

    var candidates = [];
    previewLayers.forEach(function (layer) {
      var rect = getLayerViewportRect(layer);
      if (rect) {
        candidates.push({ layer: layer, rect: rect });
      }
    });

    if (!candidates.length) {
      return null;
    }

    for (var index = 0; index < candidates.length; index += 1) {
      var candidate = candidates[index];
      if (clientX >= candidate.rect.left && clientX <= candidate.rect.right && clientY >= candidate.rect.top && clientY <= candidate.rect.bottom) {
        return {
          layer: candidate.layer,
          rect: candidate.rect,
          position: clientY < candidate.rect.top + candidate.rect.height / 2 ? "before" : "after"
        };
      }
    }

    var nearest = null;
    var nearestDistance = Infinity;
    candidates.forEach(function (candidate) {
      var midpoint = candidate.rect.top + candidate.rect.height / 2;
      var position = clientY <= midpoint ? "before" : "after";
      var edgeY = position === "before" ? candidate.rect.top : candidate.rect.bottom;
      var horizontalOverflow = 0;
      if (clientX < candidate.rect.left) {
        horizontalOverflow = candidate.rect.left - clientX;
      } else if (clientX > candidate.rect.right) {
        horizontalOverflow = clientX - candidate.rect.right;
      }
      var verticalDistance = Math.abs(clientY - edgeY);
      var distance = Math.sqrt(horizontalOverflow * horizontalOverflow + verticalDistance * verticalDistance);
      if (distance < nearestDistance) {
        nearestDistance = distance;
        nearest = {
          layer: candidate.layer,
          rect: candidate.rect,
          position: position
        };
      }
    });

    return nearest;
  }

  function getPreviewCanvasRect() {
    var canvas = root.querySelector(".builder-preview-browser__canvas");
    var rect = canvas ? canvas.getBoundingClientRect() : (previewViewport ? previewViewport.getBoundingClientRect() : null);
    if (!rect) {
      return null;
    }
    return {
      left: rect.left,
      right: rect.right,
      top: rect.top,
      bottom: rect.bottom,
      width: rect.width,
      height: rect.height
    };
  }

  function getLayerViewportRect(layer) {
    if (!layer || !layer.node || !previewFrame) {
      return null;
    }
    var frameRect = previewFrame.getBoundingClientRect();
    var nodeRect = layer.node.getBoundingClientRect();
    return {
      left: frameRect.left + nodeRect.left,
      right: frameRect.left + nodeRect.right,
      top: frameRect.top + nodeRect.top,
      bottom: frameRect.top + nodeRect.bottom,
      width: nodeRect.width,
      height: nodeRect.height
    };
  }

  function showDropIndicator(rect, position) {
    if (!dropIndicator || !previewViewport) {
      return;
    }
    var viewportRect = previewViewport.getBoundingClientRect();
    var top = position === "before" ? rect.top - viewportRect.top : rect.bottom - viewportRect.top;
    dropIndicator.hidden = false;
    dropIndicator.style.top = Math.round(top) + "px";
    dropIndicator.style.left = Math.round(rect.left - viewportRect.left + 12) + "px";
    dropIndicator.style.width = Math.max(120, Math.round(rect.width - 24)) + "px";
  }

  function hideDropIndicator() {
    if (dropIndicator) {
      dropIndicator.hidden = true;
    }
  }

  function markDropTarget(sectionId) {
    previewLayers.forEach(function (layer) {
      layer.node.classList.toggle("is-builder-drop-target", layer.sectionId === sectionId);
    });
  }

  function clearPreviewDropTargets() {
    previewLayers.forEach(function (layer) {
      layer.node.classList.remove("is-builder-drop-target");
    });
  }

  function mergeComponentLibrary(initialComponents) {
    var incoming = Array.isArray(initialComponents) ? initialComponents.slice() : [];
    var defaults = [
      { key: "hero", name: "Hero", category: "Hero", description: "High-impact hero with editorial imagery and luxury calls to action.", icon: "bi-stars", default_props: { eyebrow: "Collection", headline: "Luxury hero section", subheadline: "Editorial storytelling for the storefront.", cta: { label: "Explore", url: "#" } } },
      { key: "heading", name: "Heading", category: "Typography", description: "Premium headline block for campaign narratives and collection intros.", icon: "bi-fonts", default_props: { headline: "Premium heading" } },
      { key: "text", name: "Text", category: "Typography", description: "Refined long-form copy area for brand stories, mission, and product context.", icon: "bi-type", default_props: { title: "Brand story", body: "Refine descriptive content directly in the builder." } },
      { key: "button", name: "Button", category: "Action", description: "Luxury action button with bold emphasis for conversion-focused touchpoints.", icon: "bi-cursor", default_props: { button_text: "Explore", button_url: "#" } },
      { key: "gallery", name: "Gallery", category: "Media", description: "Curated image gallery for lookbooks, campaigns, and high-end editorial layouts.", icon: "bi-images", default_props: { title: "Gallery", items: ["Editorial frame", "Product close-up", "Campaign moment"] } },
      { key: "image", name: "Image", category: "Media", description: "Single showcase image block for focused premium visual storytelling.", icon: "bi-image", default_props: { title: "Feature image" } },
      { key: "video", name: "Video", category: "Media", description: "Motion-rich video module designed for immersive hero or feature moments.", icon: "bi-play-btn", default_props: { title: "Brand video", body: "Introduce cinematic motion into the page." } },
      { key: "product_grid", name: "Product Grid", category: "Commerce", description: "Clean commerce grid for product discovery with premium spacing and rhythm.", icon: "bi-grid-3x3-gap", default_props: { title: "Featured collection", items: ["Signature Tote", "Aurora Clutch", "Noir Edit"] } },
      { key: "featured_products", name: "Featured Products", category: "Commerce", description: "Spotlight bestsellers or curated edits in a luxury merchandising layout.", icon: "bi-bag-heart", default_props: { title: "Featured products", items: ["Best seller", "New arrival", "Limited edition"] } },
      { key: "collection", name: "Collection", category: "Commerce", description: "Curated collection block for hero merchandising and luxury product storytelling.", icon: "bi-collection", default_props: { title: "Collection spotlight", items: ["Resort capsule", "Evening edit", "Travel icons"] } },
      { key: "newsletter", name: "Newsletter", category: "Marketing", description: "Elegant email capture section with elevated brand presentation.", icon: "bi-envelope-heart", default_props: { title: "Private access", body: "Invite shoppers into launches, drops, and concierge updates.", button_text: "Join the list" } },
      { key: "testimonials", name: "Testimonials", category: "Social Proof", description: "Refined quote cards for trust-building customer and press moments.", icon: "bi-chat-quote", default_props: { title: "Client voices", items: ["Exquisite finish", "Beautiful presentation", "Luxury from start to finish"] } },
      { key: "footer", name: "Footer", category: "Global", description: "Structured footer with service links, policies, and elevated brand finish.", icon: "bi-layout-text-window-reverse", default_props: { title: "GOLD Aura", body: "Luxury footer content", items: ["Navigation", "Concierge", "Social"] } },
      { key: "navbar", name: "Navbar", category: "Global", description: "Navigation header for premium routing, collections, and conversion actions.", icon: "bi-layout-text-sidebar", default_props: { title: "GOLD Aura", items: ["Home", "Shop", "About", "Contact"], button_text: "Discover", button_url: "#" } },
      { key: "contact_section", name: "Contact", category: "Support", description: "Luxury contact block with form content, showroom information, and trust signals.", icon: "bi-chat-dots", default_props: { title: "Contact us", body: "Offer concierge support across every channel.", items: ["Email", "WhatsApp", "Showroom"] } },
      { key: "faq", name: "FAQ", category: "Support", description: "Concise accordion section for delivery, sizing, returns, and concierge questions.", icon: "bi-question-circle", default_props: { title: "Questions", body: "Tailor premium service answers directly from the builder.", items: ["Delivery", "Returns", "Gift packaging"] } },
      { key: "spacer", name: "Spacer", category: "Layout", description: "Add breathing room between sections while maintaining elegant rhythm.", icon: "bi-distribute-vertical", default_props: { title: "Spacer" } },
      { key: "divider", name: "Divider", category: "Layout", description: "Gold-accent divider for separating editorial stories and commerce moments.", icon: "bi-dash-lg", default_props: { title: "Divider" } },
      { key: "banner", name: "Banner", category: "Marketing", description: "Luxury announcement or campaign message bar with compact premium presentation.", icon: "bi-megaphone", default_props: { title: "Private sale begins tonight", items: ["Private sale begins tonight", "Signature shipping included", "New capsule now live"] } },
      { key: "countdown", name: "Countdown", category: "Marketing", description: "Launch countdown block for limited drops, events, and promotional urgency.", icon: "bi-clock-history", default_props: { title: "Launch countdown", body: "Build anticipation for the next release." } },
      { key: "map", name: "Map", category: "Support", description: "Showroom or boutique location block with elegant contact context.", icon: "bi-geo-alt", default_props: { title: "Visit the showroom", body: "Place a premium location experience inside the page." } }
    ];
    var seen = {};
    incoming.forEach(function (component) {
      var key = String(component && (component.key || normalizeComponentKey(component.name)) || "");
      if (key) {
        seen[key] = true;
      }
    });
    defaults.forEach(function (component) {
      var key = String(component.key || normalizeComponentKey(component.name));
      if (!seen[key]) {
        incoming.push(component);
        seen[key] = true;
      }
    });
    return incoming;
  }

  function normalizeComponentKey(value) {
    return String(value || "").trim().toLowerCase();
  }

  function normalizeAssetLibrary(initialAssets) {
    return (Array.isArray(initialAssets) ? initialAssets : []).map(function (asset) {
      var normalized = Object.assign({}, asset || {});
      normalized.kind = deriveAssetKind(normalized);
      return normalized;
    });
  }

  function deriveAssetKind(asset) {
    var source = [
      asset && asset.kind ? asset.kind : "",
      asset && asset.mime_type ? asset.mime_type : "",
      asset && asset.name ? asset.name : "",
      asset && asset.url ? asset.url : ""
    ].join(" ").toLowerCase();
    if (source.indexOf("svg") !== -1) {
      return "svg";
    }
    if (source.indexOf("icon") !== -1) {
      return "icon";
    }
    if (source.indexOf("video") !== -1 || /\.(mp4|webm|mov|m4v)(\?|$)/.test(source)) {
      return "video";
    }
    return "image";
  }

  function setAssetFilter(filter) {
    currentAssetFilter = filter || "all";
    Array.prototype.forEach.call(assetFilterButtons, function (button) {
      var isActive = button.getAttribute("data-builder-asset-filter") === currentAssetFilter;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-pressed", isActive ? "true" : "false");
    });
    filterAssets(assetSearch ? assetSearch.value || "" : "");
  }

  function renderInspector() {
    var selectedSection = getSelectedSection();
    var activeElement = getActiveElement();
    var selectionName = selectedSection ? selectedSection.title : (activeElement ? activeElement.label : "");
    if (selectedLabel) {
      selectedLabel.textContent = selectionName || "Select a section";
    }
    if (selectedComponent) {
      selectedComponent.textContent = selectionName || "Click a visible section in the live preview or choose one from Layers.";
    }
    if (selectedSummary) {
      selectedSummary.textContent = selectionName || "Nothing selected";
    }
    if (selectedHelp) {
      selectedHelp.textContent = activeElement && !selectedSection
        ? describeElementSelection(activeElement)
        : (selectedSection ? "Fine-tune the selected section and its visible content for this page." : "Select a section from the live page to edit its content, style, and visibility.");
    }
    if (inspectorDevice) {
      inspectorDevice.textContent = capitalize(currentDevice);
    }
    if (selectionChip) {
      selectionChip.textContent = selectionName ? selectionName + " selected" : "Select a section in the preview to begin editing.";
    }
    if (previewSelectionStatus) {
      previewSelectionStatus.textContent = selectionName || "No section selected";
    }
    updateSelectionToolbar(selectedSection, activeElement);
    renderContentControls(activeElement, selectedSection);
    renderStyleControls(activeElement);
    renderAdvancedControls(activeElement, selectedSection);
    renderVisibilityControls(activeElement);
    renderMediaControls(activeElement);
    renderSpacingControls(activeElement);
    renderTypographyControls(activeElement);
    renderAnimationControls(activeElement);
    syncInspectorAccordionState();
  }

  function renderContentControls(activeElement, selectedSection) {
    if (!contentControls) {
      return;
    }
    var sectionRecord = selectedSection ? getSectionRecord(selectedSection.sectionId) : null;
    if (!activeElement && !selectedSection) {
      contentControls.innerHTML = emptyCard("No section selected", "Pick a layer to reveal text, button, media, and link controls.");
      return;
    }
    var html = [];
    if (activeElement) {
      if (activeElement.type === "text") {
        html.push(renderControlGroup("Content", [
          renderTextareaControl("Headline or text", activeElement.content.text || "", "element-content-text")
        ]));
      }
      if (activeElement.type === "link") {
        html.push(renderControlGroup("Buttons", [
          renderTextControl("Button label", activeElement.content.text || "", "element-content-text"),
          renderTextControl("Destination link", activeElement.content.href || "", "element-content-href")
        ]));
      }
      if (activeElement.type === "image") {
        html.push(renderControlGroup("Media", [
          renderTextControl("Image source", activeElement.content.src || "", "element-content-src"),
          renderTextControl("Alt text", activeElement.content.alt || "", "element-content-alt")
        ]));
      }
    }
    if (sectionRecord && isManagedSectionRecord(sectionRecord) && !isCustomHtmlSectionRecord(sectionRecord)) {
      html.push(renderControlGroup("Section", [
        renderTextControl("Section title", sectionRecord.title || "", "section-title"),
        renderTextareaControl("Description", sectionRecord.body || "", "section-body")
      ]));
      html.push(renderControlGroup("Buttons", [
        renderTextControl("Primary button", sectionRecord.button_text || "", "section-button_text"),
        renderTextControl("Button link", sectionRecord.button_url || "", "section-button_url")
      ]));
      html.push(renderControlGroup("Media", [
        renderTextControl("Image source", sectionRecord.image_url || "", "section-image_url")
      ]));
    }
    contentControls.innerHTML = html.join("");
    bindControlInputs(contentControls, handleContentInput);
  }

  function renderStyleControls(activeElement) {
    if (!styleControls) {
      return;
    }
    if (!activeElement) {
      styleControls.innerHTML = emptyCard("Design controls", "Select a specific editable element to adjust typography, spacing, colors, and radius.");
      return;
    }
    var styles = getDeviceStyles(activeElement);
    var groups = [
      renderControlGroup("Colors", [
        renderTextControl("Text color", styles.color || "", "style-color"),
        renderTextControl("Background", styles.backgroundColor || "", "style-backgroundColor")
      ]),
      renderControlGroup("Shape", [
        renderTextControl("Border radius", styles.borderRadius || "", "style-borderRadius")
      ])
    ];

    if (activeElement.type === "image") {
      groups.push(renderControlGroup("Media", [
        renderTextControl("Object fit", styles.objectFit || "", "style-objectFit")
      ]));
    }

    styleControls.innerHTML = groups.join("");
    bindControlInputs(styleControls, handleStyleInput);
  }

  function renderMediaControls(activeElement) {
    if (!mediaControls) {
      return;
    }
    if (!activeElement) {
      mediaControls.innerHTML = emptyCard("Media controls", "Select an image or section with media to adjust image and video settings.");
      return;
    }
    mediaControls.innerHTML = [
      renderControlGroup("Media", [
        renderTextControl("Object fit", activeElement.type === "image" ? (getDeviceStyles(activeElement).objectFit || "") : "", "style-objectFit"),
        renderTextControl("Opacity", getDeviceStyles(activeElement).opacity || "", "style-opacity")
      ])
    ].join("");
    bindControlInputs(mediaControls, handleStyleInput);
  }

  function renderSpacingControls(activeElement) {
    if (!spacingControls) {
      return;
    }
    if (!activeElement) {
      spacingControls.innerHTML = emptyCard("Spacing controls", "Select an element to tune padding and margin.");
      return;
    }
    var styles = getDeviceStyles(activeElement);
    spacingControls.innerHTML = [
      renderControlGroup("Spacing", [
        renderTextControl("Padding", styles.padding || "", "style-padding"),
        renderTextControl("Margin", styles.margin || "", "style-margin"),
        renderTextControl("Gap", styles.gap || "", "style-gap")
      ])
    ].join("");
    bindControlInputs(spacingControls, handleStyleInput);
  }

  function renderTypographyControls(activeElement) {
    if (!typographyControls) {
      return;
    }
    if (!activeElement) {
      typographyControls.innerHTML = emptyCard("Typography controls", "Select text to refine font size, weight, and rhythm.");
      return;
    }
    var styles = getDeviceStyles(activeElement);
    typographyControls.innerHTML = [
      renderControlGroup("Typography", [
        renderTextControl("Font size", styles.fontSize || "", "style-fontSize"),
        renderTextControl("Font weight", styles.fontWeight || "", "style-fontWeight"),
        renderTextControl("Line height", styles.lineHeight || "", "style-lineHeight"),
        renderTextControl("Text align", styles.textAlign || "", "style-textAlign")
      ])
    ].join("");
    bindControlInputs(typographyControls, handleStyleInput);
  }

  function renderAnimationControls(activeElement) {
    if (!animationControls) {
      return;
    }
    if (!activeElement) {
      animationControls.innerHTML = emptyCard("Animation controls", "Select an element to adjust transitions and motion.");
      return;
    }
    var styles = getDeviceStyles(activeElement);
    animationControls.innerHTML = [
      renderControlGroup("Animation", [
        renderTextControl("Transition", styles.transition || "", "style-transition"),
        renderTextControl("Duration", styles.transitionDuration || "", "style-transitionDuration"),
        renderTextControl("Easing", styles.transitionTimingFunction || "", "style-transitionTimingFunction")
      ])
    ].join("");
    bindControlInputs(animationControls, handleStyleInput);
  }

  function renderAdvancedControls(activeElement, selectedSection) {
    if (!advancedControls) {
      return;
    }
    var sectionRecord = selectedSection ? getSectionRecord(selectedSection.sectionId) : null;
    var html = [];
    if (!activeElement && !selectedSection) {
      advancedControls.innerHTML = emptyCard("Advanced controls", "Select a section to reveal advanced options.");
      return;
    }
    if (activeElement) {
      var styles = getDeviceStyles(activeElement);
      html.push(renderControlGroup("Advanced", [
        renderTextControl("Border radius", styles.borderRadius || "", "style-borderRadius"),
        renderTextControl("Shadow", styles.boxShadow || "", "style-boxShadow")
      ]));
    }
    advancedControls.innerHTML = html.join("");
    bindControlInputs(advancedControls, handleContentInput);
    bindControlInputs(advancedControls, handleStyleInput);
  }

  function renderVisibilityControls(activeElement) {
    if (!visibilityControls) {
      return;
    }
    if (!activeElement) {
      visibilityControls.innerHTML = emptyCard("Device visibility", "Select a specific editable element to manage desktop, tablet, and mobile display.");
      return;
    }
    visibilityControls.innerHTML = [
      renderControlGroup("Responsive", [
        renderCheckboxControl("Desktop", isVisibleOnDevice(activeElement, "desktop"), "visibility-desktop"),
        renderCheckboxControl("Tablet", isVisibleOnDevice(activeElement, "tablet"), "visibility-tablet"),
        renderCheckboxControl("Mobile", isVisibleOnDevice(activeElement, "mobile"), "visibility-mobile")
      ])
    ].join("");
    bindControlInputs(visibilityControls, handleVisibilityInput);
  }

  function renderHistory() {
    if (!historyList) {
      return;
    }
    if (!builderState.history.length) {
      historyList.innerHTML = emptyCard("No saved versions yet", "Your first draft will appear here as soon as you save.");
      return;
    }
    historyList.innerHTML = builderState.history.map(function (entry) {
      return [
        '<article class="builder-history-item">',
        "<div><strong>v" + escapeHtml(String(entry.version_number || 0)) + "</strong><span>" + escapeHtml(capitalize(entry.status || "draft")) + "</span></div>",
        "<small>" + escapeHtml(entry.created_at || "") + "</small>",
        "</article>"
      ].join("");
    }).join("");
  }

  function renderHistoryButtons() {
    if (undoButton) {
      undoButton.disabled = historyIndex <= 0;
    }
    if (redoButton) {
      redoButton.disabled = historyIndex >= historyStack.length - 1;
    }
  }

  function toggleSidebarSection(key) {
    if (!key) {
      return;
    }
    Array.prototype.forEach.call(sidebarSections, function (section) {
      if (section.getAttribute("data-builder-sidebar-section") !== key) {
        return;
      }
      var shouldCollapse = section.getAttribute("aria-expanded") !== "false";
      section.classList.toggle("is-collapsed", shouldCollapse);
      section.setAttribute("aria-expanded", shouldCollapse ? "false" : "true");
    });
  }

  function toggleInspectorAccordion(item) {
    if (!item) {
      return;
    }
    setInspectorTab(item.getAttribute("data-builder-inspector-accordion") || "content");
  }

  function syncInspectorAccordionState() {
    Array.prototype.forEach.call(inspectorAccordionItems, function (item) {
      var tabName = item.getAttribute("data-builder-inspector-accordion");
      var isActive = tabName === currentInspectorTab;
      item.classList.toggle("is-active", isActive);
      item.setAttribute("aria-expanded", isActive ? "true" : "false");
    });
  }

  function collectPreviewLayers() {
    if (!previewDocument) {
      return [];
    }
    var selectors = [
      "[data-cms-section-id]",
      "body > header",
      "body > footer",
      "main > section",
      "main > header",
      "main > article",
      "main .about-hero",
      "main .contact-layout",
      "main .contact-faq-card",
      "main .page-hero",
      "main .ga-hero",
      "main .ga-collection",
      "main .ga-editorial",
      "main .ga-usps",
      "main .ga-newsletter",
      "footer"
    ];
    var layers = [];
    var seen = {};

    selectors.forEach(function (selector) {
      Array.prototype.forEach.call(previewDocument.querySelectorAll(selector), function (node) {
        if (!(node instanceof previewDocument.defaultView.HTMLElement)) {
          return;
        }
        if (!isLayerCandidateNode(node)) {
          return;
        }
        if (node.offsetParent === null && getComputedStyleSafe(node).position !== "fixed") {
          return;
        }
        var sectionId = ensureSectionId(node);
        if (seen[sectionId]) {
          return;
        }
        seen[sectionId] = true;
        layers.push({
          sectionId: sectionId,
          title: getLayerLabel(node),
          selector: deriveNodeSignature(node),
          icon: deriveLayerIcon(node),
          typeLabel: getLayerLabel(node),
          depth: deriveLayerDepth(node),
          node: node
        });
      });
    });

    return layers;
  }

  function ensureSectionId(node) {
    if (node.dataset.cmsSectionId) {
      return String(node.dataset.cmsSectionId);
    }
    if (!node.dataset.builderSectionId) {
      if (node.id) {
        node.dataset.builderSectionId = node.id.replace(/[^a-zA-Z0-9_-]/g, "");
      } else if (node.className && typeof node.className === "string") {
        var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
        node.dataset.builderSectionId = firstClass ? firstClass.replace(/[^a-zA-Z0-9_-]/g, "") : "";
      }
      if (!node.dataset.builderSectionId) {
        node.dataset.builderSectionId = node.tagName.toLowerCase() + "-" + Array.prototype.indexOf.call(node.parentNode ? node.parentNode.children : [node], node);
      }
    }
    return node.dataset.builderSectionId;
  }

  function resolveEditableComponentNode(target) {
    if (!target || !previewDocument || !previewDocument.body) {
      return null;
    }
    var current = target.nodeType === 3 ? target.parentElement : target;
    if (!current || typeof current.closest !== "function") {
      return null;
    }
    var instrumentedAncestor = current.closest(".builder-preview-section-node");
    if (instrumentedAncestor && isLayerCandidateNode(instrumentedAncestor)) {
      return instrumentedAncestor;
    }
    while (current && current !== previewDocument.body) {
      if (current instanceof previewDocument.defaultView.HTMLElement && isLayerCandidateNode(current)) {
        return current;
      }
      current = current.parentElement;
    }
    return null;
  }

  function isEditableComponentNode(node) {
    if (!node || !previewDocument || !(node instanceof previewDocument.defaultView.HTMLElement)) {
      return false;
    }
    if (isNonEditableBuilderNode(node)) {
      return false;
    }
    if (isLayerCandidateNode(node) || getEditableComponentType(node)) {
      return true;
    }
    return false;
  }

  function isNonEditableBuilderNode(node) {
    if (!node || typeof node.matches !== "function") {
      return true;
    }
    if (node.matches(NON_EDITABLE_SELECTOR)) {
      return true;
    }
    var text = getNodeIdentityText(node);
    return /\b(wrapper|inner|container|row|col|grid|track|slide|slider|swiper|pagination|bullet|arrow|control|overlay|helper|utility|spinner|loading|marquee|blocker)\b/.test(text)
      && !/\b(hero|gallery|product|collection|newsletter|footer|header|contact|faq|image|text|button|section)\b/.test(text);
  }

  function isLayerCandidateNode(node) {
    if (!node || isNonEditableBuilderNode(node)) {
      return false;
    }
    var type = getLayerComponentType(node);
    if (!type) {
      return false;
    }
    if (type === "header" || type === "footer" || type === "hero" || type === "newsletter" || type === "faq" || type === "contact" || type === "product_grid" || type === "gallery") {
      return true;
    }
    if (type === "section") {
      return !!(node.dataset && node.dataset.cmsSectionId) || !!node.querySelector("h1, h2, h3, p, img, a, button, form, ul, ol");
    }
    return false;
  }

  function getEditableComponentType(node) {
    if (!node || !node.tagName) {
      return "";
    }
    var tag = node.tagName.toLowerCase();
    if (tag === "img" || tag === "video" || tag === "iframe" || (node.getAttribute("data-cms-editable") || "") === "media") {
      return "image";
    }
    if (tag === "a" || tag === "button" || node.getAttribute("role") === "button") {
      return "button";
    }
    if (node.getAttribute("data-cms-editable") || /^(h1|h2|h3|h4|h5|h6|p|span|label|strong|em|small)$/i.test(tag)) {
      return "text";
    }
    return getLayerComponentType(node);
  }

  function getLayerComponentType(node) {
    if (!node || !node.tagName) {
      return "";
    }
    var tag = node.tagName.toLowerCase();
    var cmsType = normalizeEditableComponentType(node.getAttribute("data-cms-section-type") || "");
    if (cmsType) {
      return cmsType;
    }
    if (node.dataset && node.dataset.cmsSectionId) {
      return normalizeEditableComponentType(node.dataset.cmsSectionId) || "section";
    }
    var text = getNodeIdentityText(node);
    if (tag === "header" || /\b(site-header|navbar|nav|desktop-header|mobile-header|header)\b/.test(text)) {
      return "header";
    }
    if (tag === "footer" || /\b(site-footer|footer)\b/.test(text)) {
      return "footer";
    }
    if (/\b(hero|page-hero|about-hero|ga-hero|luxury-hero)\b/.test(text)) {
      return "hero";
    }
    if (/\b(newsletter|ga-newsletter|news-form)\b/.test(text)) {
      return "newsletter";
    }
    if (/\b(faq|questions)\b/.test(text)) {
      return "faq";
    }
    if (/\b(contact|contact-page|contact-layout|contact-section)\b/.test(text)) {
      return "contact";
    }
    if (/\b(product-grid|products-grid|product_grid|collection|ga-collection|commerce|catalog|boutique)\b/.test(text)) {
      return "product_grid";
    }
    if (/\b(gallery|lookbook|media-gallery)\b/.test(text)) {
      return "gallery";
    }
    if (tag === "section" || tag === "article") {
      return "section";
    }
    return "";
  }

  function normalizeEditableComponentType(value) {
    var text = String(value || "").toLowerCase().replace(/[_\s]+/g, "-");
    if (!text) {
      return "";
    }
    if (text.indexOf("hero") !== -1 || text.indexOf("banner") !== -1) {
      return "hero";
    }
    if (text.indexOf("gallery") !== -1) {
      return "gallery";
    }
    if (text.indexOf("product") !== -1 || text.indexOf("collection") !== -1 || text.indexOf("commerce") !== -1 || text.indexOf("catalog") !== -1) {
      return "product_grid";
    }
    if (text.indexOf("newsletter") !== -1 || text.indexOf("email") !== -1) {
      return "newsletter";
    }
    if (text.indexOf("footer") !== -1) {
      return "footer";
    }
    if (text.indexOf("header") !== -1 || text.indexOf("navbar") !== -1 || text.indexOf("nav") !== -1) {
      return "header";
    }
    if (text.indexOf("contact") !== -1 || text.indexOf("map") !== -1) {
      return "contact";
    }
    if (text.indexOf("faq") !== -1 || text.indexOf("question") !== -1) {
      return "faq";
    }
    if (text.indexOf("image") !== -1 || text.indexOf("media") !== -1 || text.indexOf("video") !== -1) {
      return "image";
    }
    if (text.indexOf("button") !== -1 || text.indexOf("cta") !== -1 || text.indexOf("link") !== -1) {
      return "button";
    }
    if (text.indexOf("text") !== -1 || text.indexOf("heading") !== -1 || text.indexOf("rich") !== -1 || text.indexOf("editorial") !== -1) {
      return "text";
    }
    if (text.indexOf("section") !== -1 || text.indexOf("spacer") !== -1 || text.indexOf("divider") !== -1) {
      return "section";
    }
    return "";
  }

  function getEditableComponentLabel(node) {
    var type = getEditableComponentType(node) || "section";
    return EDITABLE_COMPONENT_LABELS[type] || "Section";
  }

  function getLayerLabel(node) {
    var type = getLayerComponentType(node) || "section";
    return EDITABLE_COMPONENT_LABELS[type] || "Section";
  }

  function getNodeIdentityText(node) {
    if (!node) {
      return "";
    }
    return [
      node.tagName || "",
      node.id || "",
      node.className && typeof node.className === "string" ? node.className : "",
      node.getAttribute ? node.getAttribute("role") || "" : "",
      node.getAttribute ? node.getAttribute("data-cms-section-type") || "" : "",
      node.getAttribute ? node.getAttribute("data-cms-section-title") || "" : "",
      node.dataset && node.dataset.cmsSectionId ? node.dataset.cmsSectionId : "",
      node.dataset && node.dataset.builderSectionId ? node.dataset.builderSectionId : ""
    ].join(" ").toLowerCase();
  }

  function deriveLayerTitle(node) {
    var editableLabel = getEditableComponentLabel(node);
    if (editableLabel) {
      return editableLabel;
    }
    var titleFromData = node.getAttribute("data-cms-section-title");
    if (titleFromData) {
      return titleFromData;
    }
    var heading = node.querySelector("h1, h2, h3");
    if (heading && heading.textContent.trim()) {
      return heading.textContent.trim().slice(0, 48);
    }
    if (node.className && typeof node.className === "string") {
      var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
      if (firstClass) {
        return firstClass.replace(/[-_]/g, " ");
      }
    }
    return node.tagName.toLowerCase();
  }

  function deriveLayerIcon(node) {
    var text = ((node.className || "") + " " + (node.id || "") + " " + (node.getAttribute("data-cms-section-type") || "")).toLowerCase();
    if (text.indexOf("announcement") !== -1) {
      return "bi-megaphone";
    }
    if (text.indexOf("header") !== -1) {
      return "bi-layout-text-sidebar";
    }
    if (text.indexOf("hero") !== -1) {
      return "bi-stars";
    }
    if (text.indexOf("newsletter") !== -1) {
      return "bi-envelope-open-heart";
    }
    if (text.indexOf("faq") !== -1) {
      return "bi-question-circle";
    }
    if (text.indexOf("contact") !== -1) {
      return "bi-chat-dots";
    }
    if (text.indexOf("product") !== -1 || text.indexOf("collection") !== -1 || text.indexOf("grid") !== -1) {
      return "bi-grid-3x3-gap";
    }
    if (text.indexOf("footer") !== -1) {
      return "bi-layout-text-window-reverse";
    }
    if (text.indexOf("testimonial") !== -1) {
      return "bi-chat-quote";
    }
    return "bi-square";
  }

  function deriveLayerTypeLabel(node) {
    var editableLabel = getLayerLabel(node);
    if (editableLabel) {
      return editableLabel;
    }
    var text = ((node.className || "") + " " + (node.id || "") + " " + (node.getAttribute("data-cms-section-type") || "") + " " + node.tagName).toLowerCase();
    if (text.indexOf("announcement") !== -1) {
      return "Announcement bar";
    }
    if (text.indexOf("header") !== -1 || node.tagName.toLowerCase() === "header") {
      return "Navigation section";
    }
    if (text.indexOf("hero") !== -1) {
      return "Hero section";
    }
    if (text.indexOf("newsletter") !== -1) {
      return "Newsletter section";
    }
    if (text.indexOf("testimonial") !== -1 || text.indexOf("review") !== -1) {
      return "Testimonials section";
    }
    if (text.indexOf("faq") !== -1) {
      return "FAQ section";
    }
    if (text.indexOf("contact") !== -1) {
      return "Contact section";
    }
    if (text.indexOf("product") !== -1 || text.indexOf("collection") !== -1 || text.indexOf("grid") !== -1) {
      return "Commerce section";
    }
    if (text.indexOf("gallery") !== -1 || text.indexOf("media") !== -1 || text.indexOf("image") !== -1) {
      return "Media section";
    }
    if (node.tagName.toLowerCase() === "footer" || text.indexOf("footer") !== -1) {
      return "Footer section";
    }
    return "Page section";
  }

  function deriveLayerDepth(node) {
    if (!node || !node.parentElement || !previewDocument || !previewDocument.body) {
      return 0;
    }
    var depth = 0;
    var current = node.parentElement;
    while (current && current !== previewDocument.body) {
      if (current.matches && current.matches("[data-cms-section-id], section, header, footer, article, [data-builder-section-id]")) {
        depth += 1;
      }
      current = current.parentElement;
    }
    return Math.max(0, Math.min(depth, 3));
  }

  function deriveNodeSignature(node) {
    if (node.id) {
      return "#" + node.id;
    }
    if (node.dataset.cmsSectionId) {
      return '[data-cms-section-id="' + node.dataset.cmsSectionId + '"]';
    }
    if (node.className && typeof node.className === "string") {
      var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
      if (firstClass) {
        return "." + firstClass;
      }
    }
    return node.tagName.toLowerCase();
  }

  function loadPage(pageKey) {
    if (!pageKey || !pageApiBase) {
      return;
    }
    setFeedback("Loading page...");
    fetch(pageApiBase.replace("__page_key__", encodeURIComponent(pageKey)), {
      headers: { Accept: "application/json" },
      credentials: "same-origin"
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Failed to load builder page.");
        }
        return response.json();
      })
      .then(function (data) {
        builderState = normalizeState(data);
        selectedSectionIndex = -1;
        activeElementIndex = -1;
        previewDocument = null;
        previewLayers = [];
        seedHistory();
        renderAll();
        updateUrl(pageKey);
        loadPreview();
        setFeedback("Page loaded.");
      })
      .catch(function (error) {
        console.error(error);
        setFeedback("Unable to load the selected page.");
      });
  }

  function loadPreview() {
    if (!previewFrame) {
      return;
    }
    var previewUrl = builderState.page.preview_url || "";
    if (!previewUrl) {
      previewFrame.removeAttribute("src");
      showPreviewOverlay(true, "Live preview is unavailable for this page.");
      setFeedback("Preview unavailable.");
      return;
    }
    frameLoadToken += 1;
    var token = frameLoadToken;
    pendingPreviewSelectionId = getSelectedSectionId();
    previewDocument = null;
    previewWindow = null;
    previewLayers = [];
    clearDragDropState();
    showPreviewOverlay(true, "Loading the live storefront preview...");
    previewFrame.onload = function () {
      if (token !== frameLoadToken) {
        return;
      }
      try {
        previewDocument = previewFrame.contentDocument || previewFrame.contentWindow.document;
        previewWindow = previewFrame.contentWindow || null;
        if (previewWindow && previewWindow.__goldAuraPageBuilderRuntime && typeof previewWindow.__goldAuraPageBuilderRuntime.render === "function") {
          previewWindow.__goldAuraPageBuilderRuntime.render(cloneValue(builderState.data));
        }
        instrumentPreview();
        renderLayers();
        if (pendingPreviewSelectionId) {
          selectSectionById(pendingPreviewSelectionId, false);
        } else if (previewLayers.length) {
          selectSectionById(previewLayers[0].sectionId, false);
        }
        pendingPreviewSelectionId = "";
        setPreviewZoom(currentZoom);
        showPreviewOverlay(false, "");
        if (pendingPreviewFeedback) {
          setFeedback(pendingPreviewFeedback);
          pendingPreviewFeedback = "";
        } else {
          setFeedback("Live preview ready.");
        }
      } catch (error) {
        console.error(error);
        pendingPreviewSelectionId = "";
        pendingPreviewFeedback = "";
        showPreviewOverlay(true, "Preview is unavailable.");
        setFeedback("Preview could not be inspected.");
      }
    };
    previewFrame.src = withPreviewCacheBust(previewUrl);
  }

  function refreshPreview() {
    if (!previewFrame || !builderState.page.preview_url) {
      showPreviewOverlay(true, "Live preview is unavailable for this page.");
      setFeedback("Preview unavailable.");
      return;
    }
    setFeedback("Refreshing preview...");
    loadPreview();
  }

  function withPreviewCacheBust(url) {
    if (!url) {
      return "";
    }
    try {
      var nextUrl = new URL(url, window.location.origin);
      nextUrl.searchParams.set("builder_preview", "1");
      nextUrl.searchParams.set("builder_state", "draft");
      nextUrl.searchParams.set("_builder_preview", String(Date.now()));
      return nextUrl.toString();
    } catch (error) {
      return url;
    }
  }

  function instrumentPreview() {
    if (!previewDocument) {
      return;
    }
    ensurePreviewStyles();
    bindPreviewSurface();
    bindPreviewSelectionEvents();
    previewLayers = collectPreviewLayers();
    Array.prototype.forEach.call(previewDocument.querySelectorAll(".builder-preview-section-node"), function (node) {
      if (!previewLayers.some(function (layer) { return layer.node === node; })) {
        node.classList.remove("builder-preview-section-node", "is-builder-hovered", "is-builder-selected", "is-builder-drop-target");
        node.removeAttribute("draggable");
      }
    });
    previewLayers.forEach(function (layer) {
      layer.node.classList.add("builder-preview-section-node");
      layer.node.setAttribute("draggable", "true");
      if (layer.node.dataset.builderInstrumented === "true") {
        return;
      }
      layer.node.dataset.builderInstrumented = "true";
      layer.node.addEventListener("mouseenter", function () {
        layer.node.classList.add("is-builder-hovered");
        updateSelectionToolbarPosition(layer.node);
      });
      layer.node.addEventListener("mouseleave", function () {
        layer.node.classList.remove("is-builder-hovered");
      });
      layer.node.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        selectComponentFromPreviewEvent(event, layer);
      });
      layer.node.addEventListener("dblclick", function (event) {
        event.preventDefault();
        event.stopPropagation();
        activateInlineTextEditing(layer);
      });
      layer.node.addEventListener("dragstart", function (event) {
        handlePreviewSectionDragStart(event, layer);
      });
      layer.node.addEventListener("dragend", function () {
        clearDragDropState();
      });
    });
  }

  function ensurePreviewStyles() {
    if (!previewDocument || previewDocument.getElementById("builder-preview-style")) {
      return;
    }
    var style = previewDocument.createElement("style");
    style.id = "builder-preview-style";
    style.textContent = [
      ".builder-preview-section-node { position: relative; outline: 2px solid transparent; outline-offset: 4px; transition: outline-color 180ms ease, box-shadow 180ms ease, transform 180ms ease; cursor: pointer !important; }",
      ".builder-preview-section-node.is-builder-hovered { outline-color: rgba(67, 123, 255, 0.92); box-shadow: 0 0 0 9999px rgba(67, 123, 255, 0.03) inset; }",
      ".builder-preview-section-node.is-builder-selected { outline-color: #d4af37; box-shadow: 0 0 0 4px rgba(212, 175, 55, 0.18); }",
      ".builder-preview-section-node.is-builder-drop-target { outline-color: rgba(67, 123, 255, 1); box-shadow: 0 0 0 4px rgba(67, 123, 255, 0.18); }",
      ".builder-preview-section-node .builder-preview-section-node { outline: 0 !important; box-shadow: none !important; }",
      ".builder-preview-inline-editing { outline-color: #d4af37 !important; box-shadow: 0 0 0 4px rgba(212, 175, 55, 0.2) !important; }",
      "[data-builder-inline-editable='true'] { cursor: text !important; }"
    ].join("");
    previewDocument.head.appendChild(style);
  }

  function bindPreviewSelectionEvents() {
    if (!previewDocument || !previewDocument.documentElement || previewDocument.documentElement.dataset.builderSelectionEventsBound === "true") {
      return;
    }
    previewDocument.documentElement.dataset.builderSelectionEventsBound = "true";
    previewDocument.addEventListener("click", function (event) {
      var targetNode = resolveEditableComponentNode(event && event.target);
      if (!targetNode || !isLayerCandidateNode(targetNode)) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      selectComponentFromPreviewEvent(event, getLayerByNode(targetNode));
    }, true);
  }

  function selectComponentFromPreviewEvent(event, fallbackLayer) {
    var targetNode = resolveEditableComponentNode(event && event.target ? event.target : (fallbackLayer ? fallbackLayer.node : null));
    if (targetNode && isLayerCandidateNode(targetNode)) {
      selectSectionById(ensureSectionId(targetNode), true);
      return;
    }
    if (fallbackLayer && fallbackLayer.node && isLayerCandidateNode(fallbackLayer.node)) {
      selectSectionById(ensureSectionId(fallbackLayer.node), true);
      return;
    }
    clearSelectedSection();
  }

  function selectSectionById(sectionId, scrollIntoView) {
    previewLayers = collectPreviewLayers();
    selectedSectionIndex = previewLayers.findIndex(function (layer) {
      return layer.sectionId === sectionId;
    });
    if (selectedSectionIndex < 0) {
      activeElementIndex = -1;
      renderInspector();
      renderLayers();
      return;
    }
    highlightSelectedSection(sectionId, scrollIntoView);
    mapSelectionToElement(previewLayers[selectedSectionIndex]);
    renderLayers();
    renderInspector();
  }

  function updateSelectionToolbar(selectedSection, activeElement) {
    if (!selectionToolbar) {
      return;
    }
    var hasSelection = !!(selectedSection && selectedSection.node && isLayerCandidateNode(selectedSection.node));
    selectionToolbar.hidden = !hasSelection;
    if (hasSelection) {
      updateSelectionToolbarPosition(selectedSection.node);
    }
    Array.prototype.forEach.call(selectionToolbar.querySelectorAll("[data-builder-selection-action]"), function (button) {
      var action = button.getAttribute("data-builder-selection-action");
      var disabled = false;
      if (action === "move-up" || action === "move-down" || action === "duplicate" || action === "drag" || action === "delete") {
        disabled = !selectedSection || !selectedSection.node;
      }
      if (action === "hide") {
        disabled = !selectedSection || !selectedSection.node;
      }
      button.disabled = disabled;
    });
  }

  function handleSelectionAction(action) {
    var selectedSection = getSelectedSection();
    var activeElement = getActiveElement();
    if (action === "drag") {
      setFeedback("Drag the selected section directly in the live preview.");
      return;
    }
    if (action === "settings") {
      setInspectorTab("content");
      setFeedback("Selection settings opened.");
      return;
    }
    if ((action === "move-up" || action === "move-down") && selectedSection && selectedSection.node) {
      moveSelectedSection(action === "move-up" ? -1 : 1);
      return;
    }
    if (action === "duplicate" && selectedSection && selectedSection.node) {
      duplicateSelectedSection();
      return;
    }
    if (action === "hide" && selectedSection && selectedSection.node) {
      activeElement = getOrCreateSectionVisibilityElement(selectedSection);
      getDeviceStyles(activeElement).display = "none";
      applyElementChange(activeElement);
      pushHistorySnapshot();
      renderInspector();
      setFeedback("Selection hidden on " + currentDevice + ".");
      return;
    }
    if (action === "delete" && selectedSection && selectedSection.node) {
      deleteSelectedSection();
    }
  }

  function moveSelectedSection(direction) {
    var selectedSection = getSelectedSection();
    if (!selectedSection || !selectedSection.node || !selectedSection.node.parentNode) {
      return;
    }
    ensureSectionStructureState();
    var node = selectedSection.node;
    var sibling = direction < 0 ? node.previousElementSibling : node.nextElementSibling;
    if (!sibling) {
      setFeedback("Selection is already at the edge.");
      return;
    }
    var targetId = ensureSectionId(sibling);
    moveSectionStateRecord(selectedSection.sectionId, targetId, direction < 0 ? "before" : "after");
    syncPreviewWithState(selectedSection.sectionId, false);
    pushHistorySnapshot();
    setFeedback("Selection moved in the preview.");
  }

  function duplicateSelectedSection() {
    var selectedSection = getSelectedSection();
    if (!selectedSection || !selectedSection.node || !selectedSection.node.parentNode) {
      return;
    }
    ensureSectionStructureState();
    var existingRecord = getSectionRecord(selectedSection.sectionId);
    var sectionId = generateSectionId({ key: selectedSection.sectionId });
    var nextRecord = existingRecord ? cloneValue(existingRecord) : createCustomHtmlSectionRecord(selectedSection.node, selectedSection.sectionId, selectedSection.title);
    nextRecord.id = sectionId;
    if (isReferenceSectionRecord(nextRecord)) {
      nextRecord = createCustomHtmlSectionRecord(selectedSection.node, sectionId, selectedSection.title);
    } else if (isHiddenReferenceSectionRecord(nextRecord)) {
      nextRecord.type = BUILDER_CUSTOM_HTML_TYPE;
      nextRecord = setSectionMeta(nextRecord, {
        parent: getSectionParentSignature(selectedSection.node.parentElement),
        html: serializeSectionHtml(selectedSection.node, sectionId, selectedSection.title)
      });
    } else if (isCustomHtmlSectionRecord(nextRecord)) {
      nextRecord = setSectionMeta(nextRecord, {
        parent: getSectionParentSignature(selectedSection.node.parentElement),
        html: serializeSectionHtml(selectedSection.node, sectionId, nextRecord.title || selectedSection.title)
      });
    }
    insertSectionStateRecord(normalizeSection(nextRecord), selectedSection.sectionId, "after");
    syncPreviewWithState(sectionId, false);
    pushHistorySnapshot();
    selectSectionById(sectionId, false);
    setFeedback("Section duplicated in the preview.");
  }

  function deleteSelectedSection() {
    var selectedSection = getSelectedSection();
    if (!selectedSection || !selectedSection.node || !selectedSection.node.parentNode) {
      return;
    }
    ensureSectionStructureState();
    var existingRecord = getSectionRecord(selectedSection.sectionId);
    if (existingRecord && isManagedSectionRecord(existingRecord)) {
      removeSectionFromState(selectedSection.sectionId);
    } else {
      var hiddenRecord = createReferenceSectionRecord(selectedSection, BUILDER_HIDDEN_REFERENCE_TYPE);
      var recordIndex = builderState.data.sections.findIndex(function (section) {
        return section.id === selectedSection.sectionId;
      });
      if (recordIndex >= 0) {
        builderState.data.sections.splice(recordIndex, 1, hiddenRecord);
      } else {
        builderState.data.sections.push(hiddenRecord);
      }
    }
    syncPreviewWithState("", false);
    selectedSectionIndex = -1;
    activeElementIndex = -1;
    pushHistorySnapshot();
    renderInspector();
    clearDragDropState();
    setFeedback("Section removed from the page.");
  }

  function reorderLayerById(sourceId, targetId) {
    if (!sourceId || !targetId || sourceId === targetId) {
      return;
    }
    var sourceLayer = previewLayers.find(function (layer) {
      return layer.sectionId === sourceId;
    });
    var targetLayer = previewLayers.find(function (layer) {
      return layer.sectionId === targetId;
    });
    if (!sourceLayer || !targetLayer || !sourceLayer.node || !targetLayer.node || sourceLayer.node.parentNode !== targetLayer.node.parentNode) {
      setFeedback("Layers can only be reordered within the same page area.");
      return;
    }
    ensureSectionStructureState();
    var sourceIndex = previewLayers.indexOf(sourceLayer);
    var targetIndex = previewLayers.indexOf(targetLayer);
    moveSectionStateRecord(sourceId, targetId, sourceIndex < targetIndex ? "after" : "before");
    syncPreviewWithState(sourceId, false);
    pushHistorySnapshot();
    selectSectionById(sourceId, false);
    setFeedback("Layer reordered in the preview.");
  }

  function clearLayerDragState() {
    if (!layerList) {
      return;
    }
    layerList.querySelectorAll(".builder-layer-item").forEach(function (item) {
      item.classList.remove("is-dragging", "is-drop-target");
    });
  }

  function highlightSelectedSection(sectionId, scrollIntoView) {
    previewLayers.forEach(function (layer) {
      var isSelected = layer.sectionId === sectionId && layer.node && isLayerCandidateNode(layer.node);
      layer.node.classList.toggle("is-builder-selected", isSelected);
      if (isSelected && scrollIntoView) {
        layer.node.scrollIntoView({ block: "center", behavior: "smooth" });
      }
    });
  }

  function updateSelectionToolbarPosition(node) {
    if (!selectionToolbar || !node || !previewFrame || selectionToolbar.hidden) {
      return;
    }
    var frameRect = previewFrame.getBoundingClientRect();
    var nodeRect = node.getBoundingClientRect();
    var left = frameRect.left + nodeRect.left + nodeRect.width / 2;
    var top = frameRect.top + nodeRect.top - 12;
    var viewportRect = previewViewport ? previewViewport.getBoundingClientRect() : frameRect;
    selectionToolbar.style.left = Math.round(left - viewportRect.left) + "px";
    selectionToolbar.style.top = Math.max(16, Math.round(top - viewportRect.top)) + "px";
    selectionToolbar.style.bottom = "auto";
    selectionToolbar.style.transform = "translate(-50%, -100%)";
  }

  function mapSelectionToElement(layer) {
    var elements = builderState.data.elements;
    var matchIndex = elements.findIndex(function (element) {
      return matchesLayer(element.selector, layer);
    });
    if (matchIndex >= 0) {
      activeElementIndex = matchIndex;
      return;
    }
    var created = createElementFromLayer(layer);
    if (created) {
      builderState.data.elements.push(created);
      activeElementIndex = builderState.data.elements.length - 1;
      pushHistorySnapshot();
    } else {
      activeElementIndex = -1;
    }
  }

  function matchesLayer(selector, layer) {
    if (!selector || !layer || !layer.node) {
      return false;
    }
    try {
      return layer.node.matches(selector) || !!layer.node.querySelector(selector);
    } catch (error) {
      return false;
    }
  }

  function getLayerByNode(node) {
    if (!node) {
      return null;
    }
    var sectionId = ensureSectionId(node);
    return previewLayers.find(function (layer) {
      return layer.node === node || layer.sectionId === sectionId;
    }) || null;
  }

  function clearSelectedSection() {
    selectedSectionIndex = -1;
    activeElementIndex = -1;
    highlightSelectedSection("", false);
    renderLayers();
    renderInspector();
  }

  function createElementFromLayer(layer) {
    if (!layer || !layer.node) {
      return null;
    }
    var target = layer.node.querySelector("[data-cms-editable], h1, h2, h3, p, a, button, img") || layer.node;
    if (target.tagName === "IMG") {
      return {
        selector: deriveElementSelector(target, layer.node),
        type: "image",
        label: layer.title + " image",
        content: {
          src: target.getAttribute("src") || "",
          alt: target.getAttribute("alt") || "",
          text: "",
          href: "",
          placeholder: ""
        },
        styles: { desktop: {}, tablet: {}, mobile: {} }
      };
    }
    if (target.tagName === "A" || target.tagName === "BUTTON") {
      return {
        selector: deriveElementSelector(target, layer.node),
        type: "link",
        label: layer.title + " action",
        content: {
          text: target.textContent.trim(),
          href: target.getAttribute("href") || "",
          src: "",
          alt: "",
          placeholder: ""
        },
        styles: { desktop: {}, tablet: {}, mobile: {} }
      };
    }
    return {
      selector: deriveElementSelector(target, layer.node),
      type: "text",
      label: layer.title,
      content: {
        text: target.textContent.trim(),
        href: "",
        src: "",
        alt: "",
        placeholder: ""
      },
      styles: { desktop: {}, tablet: {}, mobile: {} }
    };
  }

  function deriveElementSelector(node, fallback) {
    if (node.id) {
      return "#" + node.id;
    }
    var rootNode = getSectionRootNode(node, fallback || node);
    var rootSelector = rootNode ? getSectionRootSelector(rootNode) : "";
    if (node === rootNode && rootSelector) {
      return rootSelector;
    }
    if (node.getAttribute("data-cms-editable") && rootSelector) {
      return rootSelector + ' [data-cms-editable="' + node.getAttribute("data-cms-editable") + '"]';
    }
    if (rootSelector) {
      return rootSelector + " " + buildScopedNodePath(node, rootNode);
    }
    if (node.className && typeof node.className === "string") {
      var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
      if (firstClass) {
        return "." + firstClass;
      }
    }
    return deriveNodeSignature(fallback || node) + " " + node.tagName.toLowerCase();
  }

  function getSectionRootNode(node, fallback) {
    if (fallback && typeof fallback.closest === "function") {
      return fallback.closest("[data-cms-section-id], [data-builder-section-id], section, header, footer, article");
    }
    if (node && typeof node.closest === "function") {
      return node.closest("[data-cms-section-id], [data-builder-section-id], section, header, footer, article");
    }
    return fallback || node || null;
  }

  function getSectionRootSelector(node) {
    if (!node) {
      return "";
    }
    if (node.dataset && node.dataset.cmsSectionId) {
      return '[data-cms-section-id="' + node.dataset.cmsSectionId + '"]';
    }
    if (node.dataset && node.dataset.builderSectionId) {
      return '[data-builder-section-id="' + node.dataset.builderSectionId + '"]';
    }
    if (node.id) {
      return "#" + node.id;
    }
    return deriveNodeSignature(node);
  }

  function buildScopedNodePath(node, rootNode) {
    var segments = [];
    var current = node;
    while (current && current !== rootNode) {
      segments.unshift(buildNodeSegment(current));
      current = current.parentElement;
    }
    return segments.join(" > ");
  }

  function buildNodeSegment(node) {
    var segment = node.tagName.toLowerCase();
    if (node.getAttribute("data-cms-editable")) {
      segment += '[data-cms-editable="' + node.getAttribute("data-cms-editable") + '"]';
    }
    segment += ":nth-of-type(" + getNodeTypeIndex(node) + ")";
    return segment;
  }

  function getNodeTypeIndex(node) {
    var index = 1;
    var sibling = node;
    while (sibling && sibling.previousElementSibling) {
      sibling = sibling.previousElementSibling;
      if (sibling.tagName === node.tagName) {
        index += 1;
      }
    }
    return index;
  }

  function getLayerById(sectionId) {
    return previewLayers.find(function (layer) {
      return layer.sectionId === sectionId;
    }) || renderedLayers.find(function (layer) {
      return layer.sectionId === sectionId;
    }) || null;
  }

  function getSectionRecord(sectionId) {
    return builderState.data.sections.find(function (section) {
      return section.id === sectionId;
    }) || null;
  }

  function isReferenceSectionRecord(record) {
    return !!record && record.type === BUILDER_REFERENCE_TYPE;
  }

  function isHiddenReferenceSectionRecord(record) {
    return !!record && record.type === BUILDER_HIDDEN_REFERENCE_TYPE;
  }

  function isCustomHtmlSectionRecord(record) {
    return !!record && record.type === BUILDER_CUSTOM_HTML_TYPE;
  }

  function isManagedSectionRecord(record) {
    return !!record && !isReferenceSectionRecord(record) && !isHiddenReferenceSectionRecord(record);
  }

  function createSectionMetaItem(meta) {
    return BUILDER_META_PREFIX + JSON.stringify(meta || {});
  }

  function getSectionMeta(record) {
    var meta = {};
    (Array.isArray(record && record.items) ? record.items : []).forEach(function (item) {
      if (typeof item !== "string" || item.indexOf(BUILDER_META_PREFIX) !== 0) {
        return;
      }
      try {
        Object.assign(meta, JSON.parse(item.slice(BUILDER_META_PREFIX.length)));
      } catch (error) {
        return;
      }
    });
    return meta;
  }

  function getSectionVisibleItems(record) {
    return (Array.isArray(record && record.items) ? record.items : []).filter(function (item) {
      return typeof item === "string" && item.indexOf(BUILDER_META_PREFIX) !== 0 && item.trim();
    });
  }

  function setSectionMeta(record, meta) {
    var nextRecord = cloneValue(record || {});
    nextRecord.items = getSectionVisibleItems(nextRecord);
    nextRecord.items.push(createSectionMetaItem(meta));
    return nextRecord;
  }

  function getSectionParentSignature(node) {
    if (!node) {
      return "main";
    }
    if (previewDocument && node === previewDocument.body) {
      return "body";
    }
    if (node.tagName && node.tagName.toLowerCase() === "main") {
      return "main";
    }
    return deriveNodeSignature(node);
  }

  function readSectionNodeContent(node, fallbackTitle) {
    var eyebrowNode = node ? node.querySelector(".builder-generated-section__eyebrow") : null;
    var titleNode = node ? node.querySelector('[data-cms-editable="headline"], h1, h2, h3') : null;
    var bodyNode = node ? node.querySelector('[data-cms-editable="body"], p') : null;
    var ctaNode = node ? node.querySelector('[data-cms-editable="cta"], a, button') : null;
    var imageNode = node ? node.querySelector("img") : null;
    return {
      eyebrow: eyebrowNode ? eyebrowNode.textContent.trim() : "",
      title: titleNode ? titleNode.textContent.trim() : String(fallbackTitle || ""),
      body: bodyNode ? bodyNode.textContent.trim() : "",
      button_text: ctaNode ? ctaNode.textContent.trim() : "",
      button_url: ctaNode && ctaNode.hasAttribute("href") ? (ctaNode.getAttribute("href") || "") : "",
      image_url: imageNode ? (imageNode.getAttribute("src") || "") : "",
      background_color: node && node.style ? node.style.background || node.style.backgroundColor || "" : "",
      text_color: node && node.style ? node.style.color || "" : ""
    };
  }

  function sanitizeClonedSectionNode(node) {
    if (!node) {
      return;
    }
    node.removeAttribute("id");
    node.removeAttribute("draggable");
    node.removeAttribute("contenteditable");
    node.removeAttribute("data-builder-inline-editable");
    node.className = String(node.className || "")
      .split(/\s+/)
      .filter(function (className) {
        return className && className.indexOf("is-builder-") !== 0 && className !== "builder-preview-inline-editing";
      })
      .join(" ");
    Array.prototype.forEach.call(node.querySelectorAll("script"), function (scriptNode) {
      if (scriptNode.parentNode) {
        scriptNode.parentNode.removeChild(scriptNode);
      }
    });
    Array.prototype.forEach.call(node.querySelectorAll("[id], [draggable], [contenteditable], [data-builder-inline-editable]"), function (child) {
      child.removeAttribute("id");
      child.removeAttribute("draggable");
      child.removeAttribute("contenteditable");
      child.removeAttribute("data-builder-inline-editable");
    });
    Array.prototype.forEach.call(node.querySelectorAll("[class]"), function (child) {
      child.className = String(child.className || "")
        .split(/\s+/)
        .filter(function (className) {
          return className && className.indexOf("is-builder-") !== 0 && className !== "builder-preview-inline-editing";
        })
        .join(" ");
    });
  }

  function serializeSectionHtml(node, sectionId, sectionTitle) {
    if (!node || !previewDocument) {
      return "";
    }
    var clone = node.cloneNode(true);
    sanitizeClonedSectionNode(clone);
    clone.setAttribute("data-builder-generated", "true");
    clone.setAttribute("data-cms-section-id", sectionId);
    clone.setAttribute("data-cms-section-type", BUILDER_CUSTOM_HTML_TYPE);
    clone.setAttribute("data-cms-section-title", sectionTitle || deriveLayerTitle(clone));
    return clone.outerHTML;
  }

  function createReferenceSectionRecord(layer, typeOverride) {
    var record = {
      id: layer.sectionId,
      type: typeOverride || BUILDER_REFERENCE_TYPE,
      eyebrow: String(layer.typeLabel || ""),
      title: String(layer.title || deriveLayerTitle(layer.node)),
      body: "",
      button_text: "",
      button_url: "",
      image_url: "",
      background_color: "",
      text_color: "",
      accent_color: "",
      layout: "reference",
      items: []
    };
    return normalizeSection(setSectionMeta(record, {
      selector: deriveNodeSignature(layer.node),
      parent: getSectionParentSignature(layer.node.parentElement)
    }));
  }

  function createComponentSectionRecord(component, sectionId, targetLayer) {
    var props = cloneValue(component && component.default_props ? component.default_props : {});
    var record = {
      id: sectionId,
      type: String((component && (component.key || normalizeComponentKey(component.name))) || "section"),
      eyebrow: String(props.eyebrow || (component && component.category) || ""),
      title: String(props.headline || props.title || (component && component.name) || ""),
      body: String(props.subheadline || props.body || (component && component.description) || ""),
      button_text: String((props.cta && props.cta.label) || props.button_label || props.button_text || ""),
      button_url: String((props.cta && props.cta.url) || props.button_url || ""),
      image_url: String(props.image_url || props.image || props.src || props.media || ""),
      background_color: String(props.background || props.background_color || ""),
      text_color: String(props.text_color || ""),
      accent_color: String(props.accent_color || ""),
      layout: String(props.layout || "editorial"),
      items: Array.isArray(props.items) ? props.items.slice() : []
    };
    return normalizeSection(setSectionMeta(record, {
      parent: getSectionParentSignature(targetLayer && targetLayer.node ? targetLayer.node.parentElement : (previewDocument ? previewDocument.querySelector("main") : null))
    }));
  }

  function createCustomHtmlSectionRecord(node, sectionId, sectionTitle) {
    var record = {
      id: sectionId,
      type: BUILDER_CUSTOM_HTML_TYPE,
      eyebrow: "",
      title: String(sectionTitle || deriveLayerTitle(node)),
      body: "",
      button_text: "",
      button_url: "",
      image_url: "",
      background_color: "",
      text_color: "",
      accent_color: "",
      layout: "custom",
      items: []
    };
    return normalizeSection(setSectionMeta(record, {
      parent: getSectionParentSignature(node ? node.parentElement : null),
      html: serializeSectionHtml(node, sectionId, sectionTitle)
    }));
  }

  function refreshManagedSectionRecord(record, layer) {
    var nextRecord = cloneValue(record || {});
    var content = readSectionNodeContent(layer.node, layer.title);
    nextRecord.id = layer.sectionId;
    nextRecord.type = String(nextRecord.type || (layer.node.dataset.cmsSectionType || "section"));
    nextRecord.eyebrow = content.eyebrow || nextRecord.eyebrow || "";
    nextRecord.title = content.title || nextRecord.title || String(layer.title || "");
    nextRecord.body = content.body || nextRecord.body || "";
    nextRecord.button_text = content.button_text || nextRecord.button_text || "";
    nextRecord.button_url = content.button_url || nextRecord.button_url || "";
    nextRecord.image_url = content.image_url || nextRecord.image_url || "";
    nextRecord.background_color = content.background_color || nextRecord.background_color || "";
    nextRecord.text_color = content.text_color || nextRecord.text_color || "";
    if (isCustomHtmlSectionRecord(nextRecord)) {
      return normalizeSection(setSectionMeta(nextRecord, {
        parent: getSectionParentSignature(layer.node.parentElement),
        html: serializeSectionHtml(layer.node, layer.sectionId, nextRecord.title)
      }));
    }
    return normalizeSection(setSectionMeta(nextRecord, {
      parent: getSectionParentSignature(layer.node.parentElement)
    }));
  }

  function ensureSectionStructureState() {
    if (!previewDocument) {
      return;
    }
    var existingRecords = {};
    builderState.data.sections.forEach(function (record) {
      existingRecords[record.id] = cloneValue(record);
    });
    var orderedSections = [];
    collectPreviewLayers().forEach(function (layer) {
      var existingRecord = existingRecords[layer.sectionId];
      if (existingRecord) {
        if (isReferenceSectionRecord(existingRecord)) {
          orderedSections.push(createReferenceSectionRecord(layer, existingRecord.type));
        } else {
          orderedSections.push(refreshManagedSectionRecord(existingRecord, layer));
        }
        return;
      }
      if (layer.node.dataset.builderGenerated === "true") {
        orderedSections.push(createCustomHtmlSectionRecord(layer.node, layer.sectionId, layer.title));
        return;
      }
      orderedSections.push(createReferenceSectionRecord(layer));
    });
    builderState.data.sections.forEach(function (record) {
      var alreadyIncluded = orderedSections.some(function (item) {
        return item.id === record.id;
      });
      if (!alreadyIncluded) {
        orderedSections.push(cloneValue(record));
      }
    });
    builderState.data.sections = orderedSections.map(normalizeSection);
  }

  function syncPreviewWithState(selectedSectionId, scrollIntoView) {
    if (!previewWindow || !previewWindow.__goldAuraPageBuilderRuntime || typeof previewWindow.__goldAuraPageBuilderRuntime.render !== "function") {
      loadPreview();
      return;
    }
    previewWindow.__goldAuraPageBuilderRuntime.render(cloneValue(builderState.data));
    previewDocument = previewFrame.contentDocument || (previewWindow ? previewWindow.document : previewDocument);
    instrumentPreview();
    previewLayers = collectPreviewLayers();
    renderLayers();
    if (selectedSectionId) {
      selectSectionById(selectedSectionId, !!scrollIntoView);
      return;
    }
    renderInspector();
  }

  function getSelectedSection() {
    return selectedSectionIndex >= 0 && previewLayers[selectedSectionIndex] ? previewLayers[selectedSectionIndex] : null;
  }

  function getSelectedSectionId() {
    var section = getSelectedSection();
    return section ? section.sectionId : "";
  }

  function getActiveElement() {
    return activeElementIndex >= 0 && builderState.data.elements[activeElementIndex] ? builderState.data.elements[activeElementIndex] : null;
  }

  function getOrCreateSectionVisibilityElement(section) {
    var selector = getSectionRootSelector(section && section.node ? section.node : null);
    var matchIndex = ensureSectionVisibilityElement(section, selector);
    activeElementIndex = matchIndex;
    return builderState.data.elements[matchIndex];
  }

  function ensureSectionVisibilityElement(section, selectorOverride) {
    var selector = selectorOverride || getSectionRootSelector(section && section.node ? section.node : null);
    var matchIndex = builderState.data.elements.findIndex(function (element) {
      return element.selector === selector;
    });
    if (matchIndex < 0) {
      builderState.data.elements.push({
        selector: selector,
        type: "text",
        label: (section && section.title ? section.title : "Section") + " visibility",
        content: { text: "", href: "", src: "", alt: "", placeholder: "" },
        styles: { desktop: {}, tablet: {}, mobile: {} }
      });
      matchIndex = builderState.data.elements.length - 1;
    }
    return matchIndex;
  }

  function isSectionVisible(sectionId) {
    var selector = resolveSectionVisibilitySelector(sectionId);
    if (!selector) {
      return true;
    }
    var matchIndex = builderState.data.elements.findIndex(function (element) {
      return element.selector === selector;
    });
    if (matchIndex < 0) {
      return true;
    }
    return isVisibleOnDevice(builderState.data.elements[matchIndex], currentDevice);
  }

  function toggleSectionVisibility(sectionId) {
    if (!sectionId) {
      return;
    }
    var layer = getLayerById(sectionId);
    var record = getSectionRecord(sectionId);
    if (!layer && !record) {
      return;
    }
    var previousActiveElementIndex = activeElementIndex;
    var selector = resolveSectionVisibilitySelector(sectionId);
    var visibilityIndex = ensureSectionVisibilityElement(layer || { title: record ? record.title : "Section", node: null }, selector);
    var visibilityElement = builderState.data.elements[visibilityIndex];
    var nextVisible = !isVisibleOnDevice(visibilityElement, currentDevice);
    if (!visibilityElement.styles[currentDevice]) {
      visibilityElement.styles[currentDevice] = {};
    }
    visibilityElement.styles[currentDevice].display = nextVisible ? "" : "none";
    applyElementChange(visibilityElement);
    activeElementIndex = previousActiveElementIndex;
    renderLayers();
    renderInspector();
    pushHistorySnapshot();
    setFeedback(((layer && layer.title) || (record && record.title) || "Section") + (nextVisible ? " shown" : " hidden") + " on " + currentDevice + ".");
  }

  function resolveSectionVisibilitySelector(sectionId) {
    var layer = previewLayers.find(function (item) {
      return item.sectionId === sectionId;
    });
    if (layer && layer.node) {
      return getSectionRootSelector(layer.node);
    }
    var record = getSectionRecord(sectionId);
    if (record) {
      return '[data-cms-section-id="' + record.id + '"], [data-builder-section-id="' + record.id + '"]';
    }
    return "";
  }

  function getDeviceStyles(element) {
    if (!element.styles) {
      element.styles = { desktop: {}, tablet: {}, mobile: {} };
    }
    if (!element.styles[currentDevice]) {
      element.styles[currentDevice] = {};
    }
    return element.styles[currentDevice];
  }

  function isVisibleOnDevice(element, device) {
    var styles = element && element.styles && element.styles[device] ? element.styles[device] : {};
    return styles.display !== "none";
  }

  function handleContentInput(input) {
    var binding = input.getAttribute("data-builder-bind") || "";
    var activeElement = getActiveElement();
    var selectedSection = getSelectedSection();

    if (binding.indexOf("element-content-") === 0 && activeElement) {
      var contentKey = binding.replace("element-content-", "");
      activeElement.content[contentKey] = input.value;
      applyElementChange(activeElement);
    }

    if (binding.indexOf("section-") === 0 && selectedSection) {
      syncSectionField(selectedSection.sectionId, binding.replace("section-", ""), input.value);
      syncPreviewWithState(selectedSection.sectionId, false);
      if (binding === "section-title") {
        renderLayers();
      }
    }

    pushHistorySnapshot();
  }

  function handleStyleInput(input) {
    var activeElement = getActiveElement();
    if (!activeElement) {
      return;
    }
    getDeviceStyles(activeElement)[input.getAttribute("data-builder-bind").replace("style-", "")] = input.value;
    applyElementChange(activeElement);
    pushHistorySnapshot();
  }

  function handleVisibilityInput(input) {
    var activeElement = getActiveElement();
    if (!activeElement) {
      return;
    }
    var device = input.getAttribute("data-builder-bind").replace("visibility-", "");
    if (!activeElement.styles[device]) {
      activeElement.styles[device] = {};
    }
    activeElement.styles[device].display = input.checked ? "" : "none";
    applyElementChange(activeElement);
    pushHistorySnapshot();
    renderVisibilityControls(activeElement);
  }

  function syncSectionField(sectionId, key, value) {
    if (!sectionId) {
      return;
    }
    var index = builderState.data.sections.findIndex(function (section) {
      return section.id === sectionId;
    });
    if (index < 0) {
      var layer = getLayerById(sectionId);
      if (layer) {
        builderState.data.sections.push(layer.node.dataset.builderGenerated === "true"
          ? createCustomHtmlSectionRecord(layer.node, sectionId, layer.title)
          : createReferenceSectionRecord(layer));
      } else {
        builderState.data.sections.push(normalizeSection({ id: sectionId }));
      }
      index = builderState.data.sections.length - 1;
    }
    builderState.data.sections[index][key] = value;
  }

  function applyElementChange(element) {
    if (!previewDocument || !element || !element.selector) {
      return;
    }
    try {
      var node = previewDocument.querySelector(element.selector);
      if (!node) {
        return;
      }
      if (element.type === "text" && typeof element.content.text === "string") {
        node.textContent = element.content.text;
      }
      if (element.type === "link") {
        if (typeof element.content.text === "string") {
          node.textContent = element.content.text;
        }
        if (node.hasAttribute("href")) {
          node.setAttribute("href", element.content.href || "");
        }
      }
      if (element.type === "image") {
        if (element.content.src) {
          node.setAttribute("src", element.content.src);
        }
        node.setAttribute("alt", element.content.alt || "");
      }
      applyResponsiveStyles(node, element.styles || {});
    } catch (error) {
      console.error(error);
    }
  }

  function insertComponentIntoPreview(componentKey, targetLayer, position) {
    var component = getComponentDefinition(componentKey);
    if (!component || !previewDocument) {
      clearDragDropState();
      return;
    }
    if (targetLayer && (!targetLayer.node || !targetLayer.node.parentNode)) {
      clearDragDropState();
      return;
    }
    ensureSectionStructureState();
    var sectionId = generateSectionId(component);
    insertSectionStateRecord(
      createComponentSectionRecord(component, sectionId, targetLayer),
      targetLayer ? targetLayer.sectionId : "",
      position
    );
    syncPreviewWithState(sectionId, true);
    pushHistorySnapshot();
    selectSectionById(sectionId, true);
    setInspectorTab("content");
    clearDragDropState();
    setFeedback((component.name || "Component") + " inserted into the page.");
  }

  function moveSectionByDrop(sourceId, targetId, position) {
    if (!sourceId || !targetId || sourceId === targetId) {
      clearDragDropState();
      return;
    }
    var sourceLayer = previewLayers.find(function (layer) { return layer.sectionId === sourceId; });
    var targetLayer = previewLayers.find(function (layer) { return layer.sectionId === targetId; });
    if (!sourceLayer || !targetLayer || !sourceLayer.node || !targetLayer.node || sourceLayer.node.parentNode !== targetLayer.node.parentNode) {
      clearDragDropState();
      return;
    }
    ensureSectionStructureState();
    moveSectionStateRecord(sourceId, targetId, position);
    syncPreviewWithState(sourceId, false);
    pushHistorySnapshot();
    selectSectionById(sourceId, false);
    clearDragDropState();
    setFeedback("Section reordered in the live preview.");
  }

  function activateInlineTextEditing(layer) {
    if (!layer || !layer.node) {
      return;
    }
    var editable = layer.node.querySelector("[data-cms-editable], h1, h2, h3, p, span, a, button");
    if (!editable) {
      return;
    }
    var target = editable;
    target.setAttribute("contenteditable", "true");
    target.setAttribute("data-builder-inline-editable", "true");
    target.classList.add("builder-preview-inline-editing");
    target.focus();
    if (previewDocument && previewDocument.getSelection) {
      var range = previewDocument.createRange();
      range.selectNodeContents(target);
      range.collapse(false);
      var selection = previewDocument.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    }
    function commitInlineEdit() {
      target.removeAttribute("contenteditable");
      target.removeAttribute("data-builder-inline-editable");
      target.classList.remove("builder-preview-inline-editing");
      updateElementFromNode(target, layer.node);
      pushHistorySnapshot();
      renderInspector();
      setFeedback("Text updated.");
      target.removeEventListener("blur", commitInlineEdit);
      target.removeEventListener("keydown", handleInlineKeydown);
    }
    function handleInlineKeydown(event) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "enter") {
        event.preventDefault();
        target.blur();
      }
      if (event.key === "Escape") {
        event.preventDefault();
        target.blur();
      }
    }
    target.addEventListener("blur", commitInlineEdit);
    target.addEventListener("keydown", handleInlineKeydown);
  }

  function updateElementFromNode(node, layerNode) {
    if (!node) {
      return;
    }
    var selector = deriveElementSelector(node, layerNode || node);
    var matchIndex = builderState.data.elements.findIndex(function (element) {
      return element.selector === selector;
    });
    if (matchIndex < 0) {
      builderState.data.elements.push(createElementFromLayer({ node: layerNode || node, title: node.textContent.trim() || "Text", selector: selector }));
      matchIndex = builderState.data.elements.length - 1;
    }
    var element = builderState.data.elements[matchIndex];
    element.selector = selector;
    if (node.tagName === "IMG") {
      element.type = "image";
      element.content.src = node.getAttribute("src") || "";
      element.content.alt = node.getAttribute("alt") || "";
    } else if (node.tagName === "A" || node.tagName === "BUTTON") {
      element.type = "link";
      element.content.text = node.textContent.trim();
      element.content.href = node.getAttribute("href") || "";
    } else {
      element.type = "text";
      element.content.text = node.textContent.trim();
    }
    applyElementChange(element);
  }

  function getComponentDefinition(componentKey) {
    return components.find(function (component) {
      return String(component.key || normalizeComponentKey(component.name)) === String(componentKey);
    }) || null;
  }

  function generateSectionId(component) {
    var base = String((component && (component.key || component.name)) || "section").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
    return base + "-" + Date.now();
  }

  function createPreviewSectionNode(component, sectionId) {
    var doc = previewDocument;
    var props = cloneValue(component.default_props || {});
    var section = doc.createElement("section");
    section.className = "builder-generated-section";
    section.dataset.cmsSectionId = sectionId;
    section.dataset.cmsSectionType = component.key || normalizeComponentKey(component.name);
    section.dataset.cmsSectionTitle = component.name || "Section";
    section.dataset.builderGenerated = "true";
    section.innerHTML = buildSectionMarkup(component, props);
    return section;
  }

  function buildSectionMarkup(component, props) {
    var title = escapeHtml((props.headline || props.title || component.name || "Section"));
    var eyebrow = escapeHtml(props.eyebrow || component.category || "Component");
    var body = escapeHtml(props.subheadline || props.body || component.description || "Luxury visual section.");
    var buttonLabel = escapeHtml((props.cta && props.cta.label) || props.button_label || props.button_text || "Explore");
    var buttonUrl = escapeAttribute((props.cta && props.cta.url) || props.button_url || "#");
    var imageUrl = escapeAttribute(props.image_url || props.image || props.src || "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?auto=format&fit=crop&w=1200&q=80");
    var componentKey = String(component.key || "").toLowerCase();
    if (componentKey.indexOf("image") !== -1 || componentKey === "gallery") {
      return '<div class="builder-generated-section__media"><img src="' + imageUrl + '" alt="' + title + '"></div><div class="builder-generated-section__copy"><span class="builder-generated-section__eyebrow">' + eyebrow + '</span><h2 data-cms-editable="headline">' + title + '</h2><p data-cms-editable="body">' + body + '</p></div>';
    }
    if (componentKey.indexOf("faq") !== -1) {
      return '<div class="builder-generated-section__copy"><span class="builder-generated-section__eyebrow">' + eyebrow + '</span><h2 data-cms-editable="headline">' + title + '</h2><div class="builder-generated-section__stack"><article><strong>Concierge delivery</strong><p data-cms-editable="body">' + body + '</p></article><article><strong>Returns</strong><p>Tailor return guidance directly from the inspector.</p></article></div></div>';
    }
    if (componentKey.indexOf("countdown") !== -1) {
      return '<div class="builder-generated-section__copy"><span class="builder-generated-section__eyebrow">' + eyebrow + '</span><h2 data-cms-editable="headline">' + title + '</h2><p data-cms-editable="body">' + body + '</p><div class="builder-generated-section__countdown"><span>08</span><span>18</span><span>42</span><span>12</span></div></div>';
    }
    return '<div class="builder-generated-section__copy"><span class="builder-generated-section__eyebrow">' + eyebrow + '</span><h2 data-cms-editable="headline">' + title + '</h2><p data-cms-editable="body">' + body + '</p><a href="' + buttonUrl + '" class="builder-generated-section__cta" data-cms-editable="cta">' + buttonLabel + '</a></div><div class="builder-generated-section__media"><img src="' + imageUrl + '" alt="' + title + '"></div>';
  }

  function ensureSectionStateRecord(component, sectionId, node, targetId, position) {
    var props = cloneValue(component.default_props || {});
    var record = {
      id: sectionId,
      type: String(component.key || normalizeComponentKey(component.name) || "section"),
      eyebrow: String(props.eyebrow || component.category || ""),
      title: String(props.headline || props.title || component.name || ""),
      body: String(props.subheadline || props.body || component.description || ""),
      button_text: String((props.cta && props.cta.label) || props.button_label || props.button_text || ""),
      button_url: String((props.cta && props.cta.url) || props.button_url || ""),
      image_url: String(props.image_url || props.image || props.src || ""),
      background_color: String(props.background || props.background_color || ""),
      text_color: String(props.text_color || ""),
      accent_color: String(props.accent_color || ""),
      layout: String(props.layout || "editorial"),
      items: Array.isArray(props.items) ? props.items.slice() : []
    };
    insertSectionStateRecord(record, targetId, position);
    updateElementCollectionForSection(node, sectionId, record.title || component.name || "Section");
  }

  function insertSectionStateRecord(record, targetId, position) {
    var sections = builderState.data.sections;
    var targetIndex = sections.findIndex(function (section) { return section.id === targetId; });
    if (targetIndex < 0) {
      sections.push(normalizeSection(record));
      return;
    }
    var insertIndex = position === "before" ? targetIndex : targetIndex + 1;
    sections.splice(insertIndex, 0, normalizeSection(record));
  }

  function moveSectionStateRecord(sourceId, targetId, position) {
    var sections = builderState.data.sections;
    var sourceIndex = sections.findIndex(function (section) { return section.id === sourceId; });
    var targetIndex = sections.findIndex(function (section) { return section.id === targetId; });
    if (sourceIndex < 0 || targetIndex < 0) {
      return;
    }
    var section = sections.splice(sourceIndex, 1)[0];
    var insertIndex = sections.findIndex(function (item) { return item.id === targetId; });
    if (insertIndex < 0) {
      sections.push(section);
      return;
    }
    sections.splice(position === "before" ? insertIndex : insertIndex + 1, 0, section);
  }

  function removeSectionFromState(sectionId) {
    builderState.data.sections = builderState.data.sections.filter(function (section) {
      return section.id !== sectionId;
    });
  }

  function updateElementCollectionForSection(node, sectionId, fallbackTitle) {
    if (!node) {
      return;
    }
    Array.prototype.forEach.call(node.querySelectorAll("[data-cms-editable], h1, h2, h3, p, a, button, img"), function (editable) {
      updateElementFromNode(editable, node);
    });
    if (!node.querySelector("[data-cms-editable], h1, h2, h3, p, a, button, img")) {
      builderState.data.elements.push({
        selector: deriveNodeSignature(node),
        type: "text",
        label: fallbackTitle || "Section",
        content: { text: node.textContent.trim(), href: "", src: "", alt: "", placeholder: "" },
        styles: { desktop: {}, tablet: {}, mobile: {} }
      });
    }
  }

  function applyResponsiveStyles(node, styles) {
    var styleMap = styles[currentDevice] || styles.desktop || {};
    resetKnownStyles(node);
    Object.keys(styleMap).forEach(function (key) {
      node.style[key] = styleMap[key] || "";
    });
  }

  function resetKnownStyles(node) {
    [
      "display",
      "color",
      "backgroundColor",
      "fontFamily",
      "fontSize",
      "fontWeight",
      "letterSpacing",
      "lineHeight",
      "textAlign",
      "padding",
      "paddingTop",
      "paddingRight",
      "paddingBottom",
      "paddingLeft",
      "margin",
      "marginTop",
      "marginRight",
      "marginBottom",
      "marginLeft",
      "width",
      "height",
      "maxWidth",
      "minHeight",
      "borderRadius",
      "borderColor",
      "borderWidth",
      "borderStyle",
      "boxShadow",
      "backgroundImage",
      "backgroundSize",
      "backgroundPosition",
      "backgroundRepeat",
      "opacity",
      "gap",
      "justifyContent",
      "alignItems",
      "gridTemplateColumns",
      "objectFit"
    ].forEach(function (key) {
      node.style[key] = "";
    });
  }

  function applyAllElementChanges() {
    builderState.data.elements.forEach(function (element) {
      applyElementChange(element);
    });
  }

  function setDevice(device) {
    currentDevice = device || "desktop";
    root.querySelectorAll("[data-builder-device]").forEach(function (button) {
      var isActive = button.getAttribute("data-builder-device") === currentDevice;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    if (previewDevice) {
      previewDevice.className = "builder-preview-device builder-preview-device--" + currentDevice;
    }
    if (previewDeviceLabel) {
      previewDeviceLabel.textContent = capitalize(currentDevice);
    }
    if (previewViewport) {
      previewViewport.setAttribute("data-preview-device", currentDevice);
    }
    setPreviewZoom(currentZoom);
    applyAllElementChanges();
  }

  function setPreviewZoom(value) {
    currentZoom = value || "1";
    if (previewZoomSelect && previewZoomSelect.value !== currentZoom) {
      previewZoomSelect.value = currentZoom;
    }
    Array.prototype.forEach.call(previewZoomButtons, function (button) {
      var isActive = button.getAttribute("data-builder-zoom-value") === currentZoom;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-pressed", isActive ? "true" : "false");
    });
    if (!previewDevice) {
      return;
    }

    if (currentZoom === "fit") {
      previewDevice.style.removeProperty("--builder-preview-scale");
      previewDevice.classList.add("is-fit-screen");
      return;
    }

    var numericZoom = parseFloat(currentZoom);
    if (isNaN(numericZoom) || numericZoom <= 0) {
      numericZoom = 1;
    }

    previewDevice.classList.remove("is-fit-screen");
    previewDevice.style.setProperty("--builder-preview-scale", String(numericZoom));
  }

  function setLibraryTab(tab) {
    currentTab = tab;
    root.querySelectorAll("[data-builder-library-tab]").forEach(function (button) {
      var isActive = button.getAttribute("data-builder-library-tab") === tab;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    root.querySelectorAll("[data-builder-library-pane]").forEach(function (pane) {
      var isActive = pane.getAttribute("data-builder-library-pane") === tab;
      pane.classList.toggle("is-active", isActive);
      pane.hidden = !isActive;
    });
    updateLibraryMeta();
  }

  function updateLibraryMeta() {
    var isComponents = currentTab === "components";
    if (libraryTitle) {
      libraryTitle.textContent = isComponents ? "Components" : "Assets";
    }
    if (libraryDescription) {
      libraryDescription.textContent = isComponents
        ? "Add polished content blocks with the existing component library."
        : "Search images and video already available for this storefront.";
    }
    if (libraryCount) {
      libraryCount.textContent = String(isComponents ? filteredComponents.length : filteredAssets.length);
    }
    updateLibraryCounts();
  }

  function updateLibraryCounts() {
    Array.prototype.forEach.call(libraryTabCounts, function (count) {
      var type = count.getAttribute("data-builder-library-tab-count");
      count.textContent = String(type === "components" ? filteredComponents.length : filteredAssets.length);
    });
    Array.prototype.forEach.call(assetFilterCounts, function (count) {
      var type = count.getAttribute("data-builder-asset-filter-count");
      count.textContent = String(getAssetCountByFilter(type));
    });
    if (libraryCount) {
      libraryCount.textContent = String(currentTab === "components" ? filteredComponents.length : filteredAssets.length);
    }
  }

  function filterAssets(query) {
    var normalized = String(query || "").trim().toLowerCase();
    filteredAssets = assets.filter(function (asset) {
      if (!matchesAssetFilter(asset, currentAssetFilter)) {
        return false;
      }
      if (!normalized) {
        return true;
      }
      return String(asset.name || "").toLowerCase().indexOf(normalized) !== -1 || String(asset.kind || "").toLowerCase().indexOf(normalized) !== -1;
    });
    renderAssets();
  }

  function filterComponents(query) {
    var normalized = String(query || "").trim().toLowerCase();
    filteredComponents = components.filter(function (component) {
      if (!normalized) {
        return true;
      }
      return [component.name, component.category, component.description].some(function (value) {
        return String(value || "").toLowerCase().indexOf(normalized) !== -1;
      });
    });
    renderComponents();
  }

  function matchesAssetFilter(asset, filter) {
    if (!filter || filter === "all") {
      return true;
    }
    return String(asset && asset.kind ? asset.kind : "").toLowerCase() === filter;
  }

  function getAssetCountByFilter(filter) {
    if (!filter || filter === "all") {
      return assets.length;
    }
    return assets.filter(function (asset) {
      return matchesAssetFilter(asset, filter);
    }).length;
  }

  function handleAssetUpload(event) {
    var input = event.target;
    var file = input && input.files ? input.files[0] : null;
    if (!file || !mediaApi) {
      return;
    }
    var formData = new FormData();
    formData.append("file", file);
    setFeedback("Uploading media...");
    fetch(mediaApi, {
      method: "POST",
      body: formData,
      credentials: "same-origin"
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Upload failed.");
        }
        return response.json();
      })
      .then(function (payload) {
        assets = Array.isArray(payload.assets) ? normalizeAssetLibrary(payload.assets) : assets;
        if (assetSearch) {
          assetSearch.value = "";
        }
        setAssetFilter(currentAssetFilter);
        setFeedback("Media uploaded successfully.");
      })
      .catch(function (error) {
        console.error(error);
        setFeedback("Media upload failed.");
      })
      .finally(function () {
        input.value = "";
      });
  }

  function persistState(mode) {
    var pageKey = builderState.page.page_key;
    var apiBase = mode === "publish" ? publishApiBase : draftApiBase;
    var selectedSectionId = getSelectedSectionId();
    if (!pageKey || !apiBase) {
      return;
    }
    setPersistingState(mode, true);
    setFeedback(mode === "publish" ? "Publishing changes..." : "Saving draft...");
    fetch(apiBase.replace("__page_key__", encodeURIComponent(pageKey)), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json"
      },
      credentials: "same-origin",
      body: JSON.stringify({
        data: builderState.data,
        seo: builderState.seo,
        note: mode === "publish" ? "Published from builder UI" : "Saved from builder UI"
      })
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Failed to persist builder changes.");
        }
        return response.json();
      })
      .then(function (payload) {
        builderState = normalizeState(payload.state || {});
        if (Array.isArray(payload.pages)) {
          pages = payload.pages;
        }
        pendingPreviewSelectionId = selectedSectionId;
        pendingPreviewFeedback = mode === "publish" ? "Changes published successfully." : "Draft saved successfully.";
        seedHistory();
        renderAll();
        loadPreview();
      })
      .catch(function (error) {
        console.error(error);
        pendingPreviewFeedback = "";
        setFeedback(mode === "publish" ? "Publishing failed." : "Saving failed.");
      })
      .finally(function () {
        setPersistingState(mode, false);
      });
  }

  function setPersistingState(mode, isPersisting) {
    var activeButton = mode === "publish" ? publishButton : saveButton;
    if (activeButton) {
      activeButton.disabled = isPersisting;
      activeButton.classList.toggle("is-loading", isPersisting);
      activeButton.setAttribute("aria-busy", isPersisting ? "true" : "false");
    }
    if (saveButton && mode === "publish") {
      saveButton.disabled = isPersisting;
    }
    if (publishButton && mode !== "publish") {
      publishButton.disabled = isPersisting;
    }
    publishWorkflowState = isPersisting ? (mode === "publish" ? "Publishing" : "Saving draft") : "Ready";
    root.setAttribute("data-builder-workflow-state", publishWorkflowState);
  }

  function seedHistory() {
    historyStack = [snapshotForHistory()];
    historyIndex = 0;
    renderHistoryButtons();
  }

  function pushHistorySnapshot() {
    var snapshot = snapshotForHistory();
    var current = historyStack[historyIndex];
    if (current && JSON.stringify(current) === JSON.stringify(snapshot)) {
      return;
    }
    historyStack = historyStack.slice(0, historyIndex + 1);
    historyStack.push(snapshot);
    historyIndex = historyStack.length - 1;
    renderHistoryButtons();
  }

  function snapshotForHistory() {
    return {
      data: cloneValue(builderState.data),
      seo: cloneValue(builderState.seo),
      selectedSectionId: getSelectedSectionId(),
      selectedSectionIndex: selectedSectionIndex,
      activeElementIndex: activeElementIndex
    };
  }

  function undoHistory() {
    if (historyIndex <= 0) {
      return;
    }
    historyIndex -= 1;
    restoreHistorySnapshot(historyStack[historyIndex]);
  }

  function redoHistory() {
    if (historyIndex >= historyStack.length - 1) {
      return;
    }
    historyIndex += 1;
    restoreHistorySnapshot(historyStack[historyIndex]);
  }

  function restoreHistorySnapshot(snapshot) {
    if (!snapshot) {
      return;
    }
    var selectedSectionId = String(snapshot.selectedSectionId || "");
    builderState.data = normalizeData(snapshot.data);
    builderState.seo = normalizeSeo(snapshot.seo || {});
    selectedSectionIndex = typeof snapshot.selectedSectionIndex === "number" ? snapshot.selectedSectionIndex : -1;
    activeElementIndex = typeof snapshot.activeElementIndex === "number" ? snapshot.activeElementIndex : -1;
    renderAll();
    if (previewDocument) {
      syncPreviewWithState(selectedSectionId, false);
      applyAllElementChanges();
      var selectedSection = getSelectedSection();
      if (selectedSection) {
        highlightSelectedSection(selectedSection.sectionId, false);
      }
    }
    renderHistoryButtons();
  }

  function updateUrl(pageKey) {
    if (!pageKey || !window.history || !window.history.replaceState) {
      return;
    }
    var nextUrl = new URL(window.location.href);
    nextUrl.searchParams.set("page", pageKey);
    window.history.replaceState({}, "", nextUrl.toString());
  }

  function showPreviewOverlay(show, message) {
    if (!previewOverlay) {
      return;
    }
    previewOverlay.hidden = !show;
    if (show && message) {
      var messageNode = previewOverlay.querySelector("p");
      if (messageNode) {
        messageNode.textContent = message;
      }
    }
  }

  function setFeedback(message) {
    if (feedback) {
      feedback.textContent = message;
    }
    root.setAttribute("data-builder-feedback-state", message || "");
  }

  function bindControlInputs(container, handler) {
    Array.prototype.forEach.call(container.querySelectorAll("[data-builder-bind]"), function (input) {
      var eventName = input.type === "checkbox" ? "change" : "input";
      input.addEventListener(eventName, function () {
        handler(input);
      });
    });
  }

  function renderTextControl(label, value, binding) {
    return [
      '<label class="builder-control">',
      "<span>" + escapeHtml(label) + "</span>",
      '<input type="text" value="' + escapeAttribute(value || "") + '" data-builder-bind="' + escapeAttribute(binding) + '">',
      "</label>"
    ].join("");
  }

  function renderTextareaControl(label, value, binding) {
    return [
      '<label class="builder-control">',
      "<span>" + escapeHtml(label) + "</span>",
      '<textarea rows="4" data-builder-bind="' + escapeAttribute(binding) + '">' + escapeHtml(value || "") + "</textarea>",
      "</label>"
    ].join("");
  }

  function renderControlGroup(title, controls) {
    return [
      '<section class="builder-control-group">',
      '<header class="builder-control-group__head"><h4>' + escapeHtml(title) + '</h4><span>' + escapeHtml(getControlGroupHint(title)) + "</span></header>",
      '<div class="builder-control-group__body">' + controls.join("") + "</div>",
      "</section>"
    ].join("");
  }

  function getControlGroupHint(title) {
    var normalized = String(title || "").toLowerCase();
    if (normalized.indexOf("typography") >= 0) {
      return "Type";
    }
    if (normalized.indexOf("color") >= 0) {
      return "Swatches";
    }
    if (normalized.indexOf("spacing") >= 0) {
      return "Layout";
    }
    if (normalized.indexOf("responsive") >= 0) {
      return capitalize(currentDevice);
    }
    if (normalized.indexOf("media") >= 0) {
      return "Media";
    }
    if (normalized.indexOf("button") >= 0) {
      return "Actions";
    }
    return "Edit";
  }

  function setInspectorTab(tab) {
    var nextTab = tab || "content";
    if (["content", "style", "layout", "typography", "animation", "responsive", "advanced"].indexOf(nextTab) === -1) {
      nextTab = "content";
    }
    currentInspectorTab = nextTab;
    Array.prototype.forEach.call(inspectorTabs, function (button) {
      var isActive = button.getAttribute("data-builder-inspector-tab") === nextTab;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    Array.prototype.forEach.call(inspectorPanes, function (pane) {
      var paneName = pane.getAttribute("data-builder-inspector-pane");
      var paneTarget = nextTab === "responsive" ? "advanced" : nextTab;
      var isActive = paneName === paneTarget || (paneTarget === "advanced" && (paneName === "advanced"));
      pane.classList.toggle("is-active", isActive);
      pane.hidden = !isActive;
    });
    syncInspectorAccordionState();
  }

  function renderCheckboxControl(label, checked, binding) {
    return [
      '<label class="builder-visibility-toggle">',
      "<span>" + escapeHtml(label) + "</span>",
      '<input type="checkbox"' + (checked ? " checked" : "") + ' data-builder-bind="' + escapeAttribute(binding) + '">',
      '<i class="bi ' + (checked ? "bi-toggle-on" : "bi-toggle-off") + '"></i>',
      "</label>"
    ].join("");
  }

  function emptyCard(title, message) {
    return '<div class="builder-empty-card"><h4>' + escapeHtml(title) + "</h4><p>" + escapeHtml(message) + "</p></div>";
  }

  function getComputedStyleSafe(node) {
    try {
      return previewDocument.defaultView.getComputedStyle(node);
    } catch (error) {
      return { position: "" };
    }
  }

  function capitalize(value) {
    if (!value) {
      return "";
    }
    return value.charAt(0).toUpperCase() + value.slice(1);
  }

  function describeElementSelection(element) {
    if (!element) {
      return "";
    }
    if (element.type === "image") {
      return "Adjust media, shape, and responsive visibility for the selected image.";
    }
    if (element.type === "link") {
      return "Update this action, its link, and the way it looks across devices.";
    }
    return "Refine text, colors, spacing, and responsive behavior for the selected content.";
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function escapeAttribute(value) {
    return escapeHtml(value).replace(/`/g, "&#96;");
  }
})();
