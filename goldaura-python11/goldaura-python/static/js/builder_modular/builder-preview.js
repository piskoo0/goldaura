function cloneValue(value) {
  return JSON.parse(JSON.stringify(value == null ? null : value));
}

function capitalize(value) {
  return value ? value.charAt(0).toUpperCase() + value.slice(1) : "";
}

function getSections(state) {
  return (state.builderState && state.builderState.data && state.builderState.data.sections) || [];
}

function getElements(state) {
  return (state.builderState && state.builderState.data && state.builderState.data.elements) || [];
}

function getLockedSections(state) {
  return (state.ui && state.ui.lockedSectionIds) || [];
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
  } catch (_error) {
    return url;
  }
}

function isLayerCandidateNode(node) {
  if (!node || !(node instanceof HTMLElement)) {
    return false;
  }
  if (node.getAttribute("data-builder-generated") === "true") {
    return true;
  }
  return !!(node.matches && node.matches("[data-cms-section-id], [data-builder-section-id], main > section, main > header, main > article, footer"));
}

function deriveNodeSignature(node) {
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
  if (node.className && typeof node.className === "string") {
    var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
    if (firstClass) {
      return "." + firstClass;
    }
  }
  return node.tagName ? node.tagName.toLowerCase() : "";
}

function ensureSectionId(node) {
  if (!node) {
    return "";
  }
  if (node.dataset && node.dataset.cmsSectionId) {
    return String(node.dataset.cmsSectionId);
  }
  if (!node.dataset.builderSectionId) {
    if (node.id) {
      node.dataset.builderSectionId = node.id.replace(/[^a-zA-Z0-9_-]/g, "");
    } else if (node.className && typeof node.className === "string") {
      var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
      if (firstClass) {
        node.dataset.builderSectionId = firstClass.replace(/[^a-zA-Z0-9_-]/g, "");
      }
    }
    if (!node.dataset.builderSectionId) {
      var siblings = node.parentNode && node.parentNode.children ? node.parentNode.children : [node];
      node.dataset.builderSectionId = (node.tagName ? node.tagName.toLowerCase() : "section") + "-" + Array.prototype.indexOf.call(siblings, node);
    }
  }
  return String(node.dataset.builderSectionId || "");
}

function deriveLayerTitle(node) {
  if (!node) {
    return "Section";
  }
  if (node.dataset && node.dataset.cmsSectionTitle) {
    return String(node.dataset.cmsSectionTitle);
  }
  var heading = node.querySelector("[data-cms-editable='headline'], h1, h2, h3");
  if (heading && heading.textContent.trim()) {
    return heading.textContent.trim();
  }
  return node.tagName ? capitalize(node.tagName.toLowerCase()) : "Section";
}

function collectPreviewLayers(previewDocument) {
  if (!previewDocument) {
    return [];
  }
  var selectors = [
    "[data-cms-section-id]",
    "main > section",
    "main > header",
    "main > article",
    "footer",
  ];
  var layers = [];
  var seen = {};

  selectors.forEach(function (selector) {
    Array.prototype.forEach.call(previewDocument.querySelectorAll(selector), function (node) {
      if (!(node instanceof HTMLElement)) {
        return;
      }
      if (node.offsetParent === null && previewDocument.defaultView.getComputedStyle(node).position !== "fixed") {
        return;
      }
      if (!isLayerCandidateNode(node)) {
        return;
      }
      var sectionId = ensureSectionId(node);
      if (!sectionId || seen[sectionId]) {
        return;
      }
      seen[sectionId] = true;
      layers.push({
        sectionId: sectionId,
        node: node,
        title: deriveLayerTitle(node),
        typeLabel: node.dataset.cmsSectionType || (node.tagName ? node.tagName.toLowerCase() : "section"),
      });
    });
  });

  return layers;
}

function getSectionRootNode(node) {
  if (!node || typeof node.closest !== "function") {
    return null;
  }
  return node.closest("[data-cms-section-id], [data-builder-section-id], section, header, footer, article");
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
  return deriveNodeSignature(node);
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

function buildNodeSegment(node) {
  var segment = node.tagName.toLowerCase();
  if (node.getAttribute("data-cms-editable")) {
    segment += '[data-cms-editable="' + node.getAttribute("data-cms-editable") + '"]';
  }
  segment += ":nth-of-type(" + getNodeTypeIndex(node) + ")";
  return segment;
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

function deriveElementSelector(node, rootNode) {
  if (!node) {
    return "";
  }
  if (node.id) {
    return "#" + node.id;
  }
  var sectionRoot = rootNode || getSectionRootNode(node);
  var rootSelector = getSectionRootSelector(sectionRoot);
  if (node === sectionRoot && rootSelector) {
    return rootSelector;
  }
  if (node.getAttribute("data-cms-editable") && rootSelector) {
    return rootSelector + ' [data-cms-editable="' + node.getAttribute("data-cms-editable") + '"]';
  }
  if (rootSelector) {
    return rootSelector + " " + buildScopedNodePath(node, sectionRoot);
  }
  return deriveNodeSignature(node);
}

function createElementFromNode(node, sectionNode, title) {
  if (!node) {
    return null;
  }
  if (node.tagName === "IMG") {
    return {
      selector: deriveElementSelector(node, sectionNode),
      type: "image",
      label: (title || "Section") + " image",
      content: {
        src: node.getAttribute("src") || "",
        alt: node.getAttribute("alt") || "",
        text: "",
        href: "",
        placeholder: "",
      },
      styles: { desktop: {}, tablet: {}, mobile: {} },
    };
  }
  if (node.tagName === "A" || node.tagName === "BUTTON") {
    return {
      selector: deriveElementSelector(node, sectionNode),
      type: "link",
      label: (title || "Section") + " action",
      content: {
        text: node.textContent.trim(),
        href: node.getAttribute("href") || "",
        src: "",
        alt: "",
        placeholder: "",
      },
      styles: { desktop: {}, tablet: {}, mobile: {} },
    };
  }
  return {
    selector: deriveElementSelector(node, sectionNode),
    type: "text",
    label: title || "Text",
    content: {
      text: node.textContent.trim(),
      href: "",
      src: "",
      alt: "",
      placeholder: "",
    },
    styles: { desktop: {}, tablet: {}, mobile: {} },
  };
}

function mapSelectionToElement(state, previewState, store) {
  var selection = state.ui.selection || {};
  if (!selection.sectionId) {
    return;
  }
  var layer = previewState.layers.find(function (item) {
    return item.sectionId === selection.sectionId;
  });
  if (!layer || !layer.node) {
    return;
  }

  var elements = getElements(state);
  var rootSelector = getSectionRootSelector(layer.node);
  var elementIndex = elements.findIndex(function (element) {
    return element.selector === rootSelector || element.selector.indexOf(rootSelector) === 0;
  });
  if (elementIndex >= 0) {
    store.actions.setSelection(selection.sectionId, elementIndex);
    return;
  }

  var editable = layer.node.querySelector("[data-cms-editable], h1, h2, h3, p, a, button, img") || layer.node;
  var nextElement = createElementFromNode(editable, layer.node, layer.title);
  if (nextElement) {
    store.actions.upsertElement(nextElement, selection.sectionId);
  }
}

function applyResponsiveStyles(node, styles, device) {
  var styleMap = styles && (styles[device] || styles.desktop) ? (styles[device] || styles.desktop) : {};
  [
    "display", "color", "backgroundColor", "fontFamily", "fontSize", "fontWeight", "letterSpacing", "lineHeight", "textAlign",
    "padding", "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "margin", "marginTop", "marginRight", "marginBottom", "marginLeft",
    "width", "height", "maxWidth", "minHeight", "borderRadius", "borderColor", "borderWidth", "borderStyle", "boxShadow",
    "backgroundImage", "backgroundSize", "backgroundPosition", "backgroundRepeat", "opacity", "gap", "justifyContent", "alignItems", "gridTemplateColumns", "objectFit"
  ].forEach(function (key) {
    node.style[key] = "";
  });
  Object.keys(styleMap || {}).forEach(function (key) {
    node.style[key] = styleMap[key] || "";
  });
}

function applyElementChange(previewDocument, state, element) {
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
    applyResponsiveStyles(node, element.styles || {}, state.ui.currentDevice || "desktop");
  } catch (_error) {
    return;
  }
}

function ensurePreviewStyles(previewDocument) {
  if (!previewDocument || previewDocument.getElementById("builder-modular-preview-styles")) {
    return;
  }
  var style = previewDocument.createElement("style");
  style.id = "builder-modular-preview-styles";
  style.textContent = [
    ".builder-preview-section-node { position: relative; outline: 2px solid transparent; outline-offset: 4px; transition: outline-color 180ms ease, box-shadow 180ms ease, transform 180ms ease; cursor: pointer !important; }",
    ".builder-preview-section-node.is-builder-hovered { outline-color: rgba(59, 130, 246, 0.95); box-shadow: 0 0 0 9999px rgba(59, 130, 246, 0.03) inset; }",
    ".builder-preview-section-node.is-builder-selected { outline-color: #d4af37; box-shadow: 0 0 0 4px rgba(212, 175, 55, 0.18); }",
    ".builder-preview-section-node.is-builder-drop-target { outline-color: #3b82f6; box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.18); }",
    ".builder-preview-section-node .builder-preview-section-node { outline: 0 !important; box-shadow: none !important; }",
    ".builder-preview-inline-editing { outline: 2px solid #d4af37 !important; outline-offset: 6px !important; box-shadow: 0 0 0 6px rgba(212, 175, 55, 0.14) !important; }",
    "[data-builder-inline-editable='true'] { cursor: text !important; }"
  ].join("");
  previewDocument.head.appendChild(style);
}

function updateSelectionToolbarPosition(dom, node) {
  if (!dom.selectionToolbar || !node || !dom.previewFrame) {
    return;
  }
  var frameRect = dom.previewFrame.getBoundingClientRect();
  var nodeRect = node.getBoundingClientRect();
  var viewportRect = dom.previewViewport ? dom.previewViewport.getBoundingClientRect() : frameRect;
  var left = frameRect.left + nodeRect.left + nodeRect.width / 2;
  var top = frameRect.top + nodeRect.top - 12;
  dom.selectionToolbar.style.left = Math.round(left - viewportRect.left) + "px";
  dom.selectionToolbar.style.top = Math.max(16, Math.round(top - viewportRect.top)) + "px";
  dom.selectionToolbar.style.bottom = "auto";
  dom.selectionToolbar.style.transform = "translate(-50%, -100%)";
}

function highlightSelectedSection(previewState, sectionId) {
  previewState.layers.forEach(function (layer) {
    var isSelected = layer.sectionId === sectionId;
    layer.node.classList.toggle("is-builder-selected", isSelected);
    if (!isSelected) {
      layer.node.classList.remove("is-builder-drop-target");
    }
  });
}

function applyVisibilityState(state, layer) {
  var currentDevice = state.ui.currentDevice || "desktop";
  var element = getElements(state).find(function (item) {
    return item.selector === '[data-cms-section-id="' + layer.sectionId + '"], [data-builder-section-id="' + layer.sectionId + '"]'
      || item.selector === '[data-cms-section-id="' + layer.sectionId + '"]'
      || item.selector === '[data-builder-section-id="' + layer.sectionId + '"]';
  });
  var styles = element && element.styles ? element.styles[currentDevice] || {} : {};
  layer.node.style.display = styles.display === "none" ? "none" : "";
}

function applyLockState(state, layer) {
  layer.node.classList.toggle("is-builder-locked", getLockedSections(state).indexOf(layer.sectionId) >= 0);
}

function updateElementFromNode(previewDocument, store, state, node, sectionNode, title) {
  if (!node) {
    return;
  }
  var element = createElementFromNode(node, sectionNode, title);
  if (!element) {
    return;
  }
  store.actions.upsertElement(element, (state.ui.selection && state.ui.selection.sectionId) || "");
  applyElementChange(previewDocument, store.getState(), element);
}

function activateInlineTextEditing(previewDocument, store, state, layer) {
  if (!layer || !layer.node) {
    return;
  }
  var editable = layer.node.querySelector("[data-cms-editable], h1, h2, h3, p, span, a, button");
  if (!editable) {
    return;
  }
  editable.setAttribute("contenteditable", "true");
  editable.setAttribute("data-builder-inline-editable", "true");
  editable.classList.add("builder-preview-inline-editing");
  editable.focus();

  var selection = previewDocument.getSelection ? previewDocument.getSelection() : null;
  if (selection && previewDocument.createRange) {
    var range = previewDocument.createRange();
    range.selectNodeContents(editable);
    range.collapse(false);
    selection.removeAllRanges();
    selection.addRange(range);
  }

  function commit() {
    editable.removeAttribute("contenteditable");
    editable.removeAttribute("data-builder-inline-editable");
    editable.classList.remove("builder-preview-inline-editing");
    updateElementFromNode(previewDocument, store, state, editable, layer.node, layer.title);
    store.actions.pushHistorySnapshot();
    store.actions.setFeedback("Text updated.");
    editable.removeEventListener("blur", commit);
    editable.removeEventListener("keydown", handleKeydown);
  }

  function handleKeydown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      editable.blur();
    }
    if (event.key === "Escape") {
      event.preventDefault();
      editable.blur();
    }
  }

  editable.addEventListener("blur", commit);
  editable.addEventListener("keydown", handleKeydown);
}

function getDropPosition(targetNode, clientY) {
  var rect = targetNode.getBoundingClientRect();
  return clientY < rect.top + rect.height / 2 ? "before" : "after";
}

export function createPreviewModule(core) {
  var dom = core.dom;
  var store = core.store;
  var previewState = {
    document: null,
    window: null,
    layers: [],
    dragSectionId: "",
    dropTargetSectionId: "",
    dropPosition: "after",
  };

  function setDeviceClass(device) {
    if (!dom.previewDevice) {
      return;
    }
    dom.previewDevice.className = "builder-preview-device builder-preview-device--" + device;
  }

  function resetDropIndicator() {
    previewState.dropTargetSectionId = "";
    previewState.dropPosition = "after";
    if (dom.dropIndicator) {
      dom.dropIndicator.hidden = true;
      dom.dropIndicator.style.top = "";
    }
    previewState.layers.forEach(function (layer) {
      layer.node.classList.remove("is-builder-drop-target");
    });
  }

  function syncLayerSelection() {
    var state = store.getState();
    highlightSelectedSection(previewState, state.ui.selection.sectionId || "");
    var selectedLayer = previewState.layers.find(function (layer) {
      return layer.sectionId === state.ui.selection.sectionId;
    });
    if (selectedLayer) {
      updateSelectionToolbarPosition(dom, selectedLayer.node);
      mapSelectionToElement(state, previewState, store);
    }
  }

function syncPreviewWithState() {
    var state = store.getState();
    if (previewState.window && previewState.window.__goldAuraPageBuilderRuntime && typeof previewState.window.__goldAuraPageBuilderRuntime.render === "function") {
      previewState.window.__goldAuraPageBuilderRuntime.render(cloneValue(state.builderState.data));
    }
    previewState.layers = collectPreviewLayers(previewState.document);
    instrumentPreview();
    previewState.layers.forEach(function (layer) {
      applyVisibilityState(state, layer);
      applyLockState(state, layer);
    });
    getElements(state).forEach(function (element) {
      applyElementChange(previewState.document, state, element);
    });
    syncLayerSelection();
  }

  function instrumentPreview() {
    if (!previewState.document) {
      return;
    }
    ensurePreviewStyles(previewState.document);
    previewState.layers = collectPreviewLayers(previewState.document);

    previewState.layers.forEach(function (layer) {
      layer.node.classList.add("builder-preview-section-node");
      layer.node.setAttribute("draggable", "true");
      if (layer.node.dataset.builderModularBound === "true") {
        return;
      }
      layer.node.dataset.builderModularBound = "true";

      layer.node.addEventListener("mouseenter", function () {
        layer.node.classList.add("is-builder-hovered");
        updateSelectionToolbarPosition(dom, layer.node);
      });

      layer.node.addEventListener("mouseleave", function () {
        layer.node.classList.remove("is-builder-hovered");
      });

      layer.node.addEventListener("click", function (event) {
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          store.actions.setFeedback("This section is locked. Unlock it from Layers to move or delete it.");
        }
        if (event.shiftKey) {
          store.actions.setSelection(layer.sectionId, -1, true);
        } else {
          store.actions.setSelection(layer.sectionId);
        }
        event.preventDefault();
        event.stopPropagation();
      });

      layer.node.addEventListener("dblclick", function (event) {
        event.preventDefault();
        event.stopPropagation();
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          store.actions.setFeedback("Unlock this section before editing its content.");
          return;
        }
        activateInlineTextEditing(previewState.document, store, store.getState(), layer);
      });

      layer.node.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        store.actions.setSelection(layer.sectionId);
        store.actions.setFeedback("Context actions live in the selection toolbar.");
      });

      layer.node.addEventListener("dragstart", function (event) {
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          event.preventDefault();
          store.actions.setFeedback("Unlock this section before dragging it.");
          return;
        }
        previewState.dragSectionId = layer.sectionId;
        if (event.dataTransfer) {
          event.dataTransfer.effectAllowed = "move";
          event.dataTransfer.setData("text/plain", layer.sectionId);
        }
      });

      layer.node.addEventListener("dragover", function (event) {
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          return;
        }
        event.preventDefault();
        previewState.dropTargetSectionId = layer.sectionId;
        previewState.dropPosition = getDropPosition(layer.node, event.clientY);
        layer.node.classList.add("is-builder-drop-target");
        if (dom.dropIndicator) {
          dom.dropIndicator.hidden = false;
          var rect = layer.node.getBoundingClientRect();
          var viewportRect = dom.previewViewport ? dom.previewViewport.getBoundingClientRect() : dom.previewFrame.getBoundingClientRect();
          var indicatorTop = previewState.dropPosition === "before" ? rect.top - viewportRect.top : rect.bottom - viewportRect.top;
          dom.dropIndicator.style.top = Math.round(indicatorTop) + "px";
        }
      });

      layer.node.addEventListener("dragleave", function () {
        layer.node.classList.remove("is-builder-drop-target");
      });

      layer.node.addEventListener("drop", function (event) {
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          event.preventDefault();
          resetDropIndicator();
          store.actions.setFeedback("Unlock this section before dropping here.");
          return;
        }
        event.preventDefault();
        var componentKey = event.dataTransfer ? event.dataTransfer.getData("application/x-builder-component") : "";
        if (componentKey) {
          store.actions.insertSectionFromComponent(componentKey, layer.sectionId, previewState.dropPosition);
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Component inserted into the canvas.");
          syncPreviewWithState();
          resetDropIndicator();
          return;
        }
        if (previewState.dragSectionId && previewState.dragSectionId !== layer.sectionId) {
          store.actions.reorderSections(previewState.dragSectionId, layer.sectionId, previewState.dropPosition);
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Section reordered in the canvas.");
          syncPreviewWithState();
          resetDropIndicator();
        }
      });
    });

    if (previewState.document && previewState.document.documentElement && previewState.document.documentElement.dataset.builderPreviewBound !== "true") {
      previewState.document.documentElement.dataset.builderPreviewBound = "true";
      previewState.document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
          store.actions.clearSelection();
        }
      });
      previewState.document.addEventListener("click", function (event) {
        if (!event.target.closest("[data-cms-section-id], [data-builder-section-id], section, header, footer, article")) {
          store.actions.clearSelection();
        }
      }, true);
    }
  }

  function onFrameLoad() {
    previewState.document = dom.previewFrame.contentDocument || (dom.previewFrame.contentWindow ? dom.previewFrame.contentWindow.document : null);
    previewState.window = dom.previewFrame.contentWindow || null;
    if (previewState.window && previewState.window.__goldAuraPageBuilderRuntime && typeof previewState.window.__goldAuraPageBuilderRuntime.render === "function") {
      previewState.window.__goldAuraPageBuilderRuntime.render(cloneValue(store.getState().builderState.data));
    }
    instrumentPreview();
    syncPreviewWithState();
    store.actions.setPreviewLoading(false);
    store.actions.setFeedback("Live preview ready.");
  }

  return {
    mount: function mount() {
      if (!dom.previewFrame) {
        return;
      }

      dom.previewFrame.addEventListener("load", onFrameLoad);

      if (dom.previewSurface) {
        dom.previewSurface.addEventListener("dragover", function (event) {
          event.preventDefault();
          if (event.dataTransfer) {
            event.dataTransfer.dropEffect = "copy";
          }
          if (dom.dropIndicator) {
            dom.dropIndicator.hidden = false;
          }
        });

        dom.previewSurface.addEventListener("drop", function (event) {
          event.preventDefault();
          var componentKey = event.dataTransfer ? event.dataTransfer.getData("application/x-builder-component") : "";
          if (componentKey) {
            var state = store.getState();
            store.actions.insertSectionFromComponent(componentKey, state.ui.selection.sectionId || "", state.ui.selection.sectionId ? "after" : "append");
            store.actions.pushHistorySnapshot();
            store.actions.setFeedback("Component inserted into the page.");
            syncPreviewWithState();
          }
          resetDropIndicator();
        });
      }

      document.addEventListener("dragend", function () {
        previewState.dragSectionId = "";
        resetDropIndicator();
      });
    },

    render: function render(state, reason) {
      var page = state.builderState.page || {};
      var previewUrl = page.preview_url || "";

      if (dom.previewLink) {
        dom.previewLink.href = previewUrl || "#";
      }
      if (dom.previewAddress) {
        dom.previewAddress.textContent = previewUrl || "Live preview unavailable";
      }
      if (dom.previewDeviceLabel) {
        dom.previewDeviceLabel.textContent = capitalize(state.ui.currentDevice);
      }

      setDeviceClass(state.ui.currentDevice);

      if (dom.previewDevice) {
        if (state.ui.currentZoom === "fit") {
          dom.previewDevice.style.removeProperty("--builder-preview-scale");
        } else {
          dom.previewDevice.style.setProperty("--builder-preview-scale", String(parseFloat(state.ui.currentZoom || "1") || 1));
        }
      }

      dom.zoomButtons.forEach(function (button) {
        var isActive = button.getAttribute("data-builder-zoom-value") === state.ui.currentZoom;
        button.classList.toggle("is-active", isActive);
      });

      if (dom.previewOverlay) {
        dom.previewOverlay.hidden = !state.ui.previewLoading;
      }

      if (reason === "data:page-payload" || reason === "mount") {
        if (dom.previewFrame && previewUrl) {
          store.actions.setPreviewLoading(true);
          dom.previewFrame.src = withPreviewCacheBust(previewUrl);
        }
      } else if (previewState.document && /^(ui:selection|ui:selection-clear|data:update-selected-section|data:update-selected-element-content|data:update-selected-element-style|data:insert-section|data:reorder-sections|data:delete-section|data:duplicate-section|data:move-selection|data:upsert-element|data:apply-asset|data:toggle-section-visibility|ui:toggle-section-lock|ui:device|history:undo|history:redo|history:jump)/.test(reason || "")) {
        syncPreviewWithState();
      }
    },
  };
}
