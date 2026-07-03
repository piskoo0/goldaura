function cloneValue(value) {
  return JSON.parse(JSON.stringify(value == null ? null : value));
}

function capitalize(value) {
  return value ? value.charAt(0).toUpperCase() + value.slice(1) : "";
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
  var className = String(node.className || "").toLowerCase();
  if (/(section|hero|banner|collection|gallery|feature|newsletter|testimonial|faq|footer)/.test(className)) {
    return true;
  }
  return !!(node.matches && node.matches("[data-cms-section-id], [data-builder-section-id], main > section, main > header, main > article, footer"));
}

function ensureSectionId(node) {
  if (!node) {
    return "";
  }
  if (node.dataset && node.dataset.cmsSectionId) {
    return String(node.dataset.cmsSectionId);
  }
  if (!node.dataset.builderSectionId) {
    var siblings = node.parentNode && node.parentNode.children ? node.parentNode.children : [node];
    node.dataset.builderSectionId = (node.tagName ? node.tagName.toLowerCase() : "section") + "-" + Array.prototype.indexOf.call(siblings, node);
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
  var previewWindow = previewDocument.defaultView || null;
  var selectors = [
    "[data-cms-section-id]",
    "[data-builder-section-id]",
    "main > section",
    "main > header",
    "main > article",
    "main > div",
    "main > *",
    "body > header",
    "body > main",
    "body > footer",
    "footer",
  ];
  var layers = [];
  var seen = {};

  selectors.forEach(function (selector) {
    Array.prototype.forEach.call(previewDocument.querySelectorAll(selector), function (node) {
      if (!(node instanceof HTMLElement)) {
        return;
      }
      var computedStyle = previewWindow && typeof previewWindow.getComputedStyle === "function"
        ? previewWindow.getComputedStyle(node)
        : null;
      if (computedStyle && (computedStyle.display === "none" || computedStyle.visibility === "hidden" || computedStyle.opacity === "0")) {
        return;
      }
      if (!isLayerCandidateNode(node)) {
        return;
      }
      if (node.children && node.children.length === 1 && /^(div|section|article)$/i.test(node.tagName)) {
        var firstChild = node.children[0];
        if (firstChild instanceof HTMLElement && isLayerCandidateNode(firstChild)) {
          node = firstChild;
        }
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

function createSerializablePreviewLayers(layers) {
  return (layers || []).map(function (layer) {
    return {
      sectionId: layer.sectionId,
      title: layer.title,
      typeLabel: layer.typeLabel,
    };
  });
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
  return node.tagName ? node.tagName.toLowerCase() : "";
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
  return node.tagName ? node.tagName.toLowerCase() : "";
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
        text: node.innerHTML.trim(),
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
      text: node.innerHTML.trim(),
      href: "",
      src: "",
      alt: "",
      placeholder: "",
    },
    styles: { desktop: {}, tablet: {}, mobile: {} },
  };
}

function createSectionStyleElement(sectionNode, title) {
  return {
    selector: deriveElementSelector(sectionNode, sectionNode),
    type: "section",
    label: (title || "Section") + " container",
    content: {
      text: "",
      href: "",
      src: "",
      alt: "",
      placeholder: "",
    },
    styles: { desktop: {}, tablet: {}, mobile: {} },
  };
}

function isSelectorInsideSection(selector, rootSelector) {
  return selector === rootSelector || selector.indexOf(rootSelector + " ") === 0;
}

function isElementSelectionCandidate(node) {
  return !!(node && node.matches && node.matches("[data-cms-editable], h1, h2, h3, h4, h5, h6, p, span, a, button, img, li"));
}

function resolveSelectableNode(target, sectionNode) {
  if (!target || !sectionNode || typeof target.closest !== "function") {
    return null;
  }
  var candidate = target.closest("[data-cms-editable], h1, h2, h3, h4, h5, h6, p, span, a, button, img, li");
  if (!candidate || !sectionNode.contains(candidate) || candidate === sectionNode) {
    return null;
  }
  return candidate;
}

function selectNestedElement(store, state, sectionId, node, sectionNode, title) {
  if (!node) {
    return false;
  }
  var nextElement = createElementFromNode(node, sectionNode, title);
  if (!nextElement) {
    return false;
  }
  var elements = getElements(state);
  var existingIndex = elements.findIndex(function (element) {
    return element.selector === nextElement.selector;
  });
  if (existingIndex >= 0) {
    store.actions.setSelection(sectionId, existingIndex);
  } else {
    store.actions.upsertElement(nextElement, sectionId);
  }
  return true;
}

function mapSelectionToElement(state, previewState, store) {
  var selection = state.ui.selection || {};
  var groupIds = Array.isArray(selection.groupIds) ? selection.groupIds : [];
  if (groupIds.length > 1) {
    return;
  }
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
  var selectedElement = typeof selection.elementIndex === "number" && selection.elementIndex >= 0
    ? elements[selection.elementIndex]
    : null;
  if (selectedElement && isSelectorInsideSection(String(selectedElement.selector || ""), rootSelector)) {
    return;
  }
  var exactRootIndex = elements.findIndex(function (element) {
    return element.selector === rootSelector;
  });
  if (exactRootIndex >= 0) {
    store.actions.setSelection(selection.sectionId, exactRootIndex);
    return;
  }
  var nextElement = createSectionStyleElement(layer.node, layer.title);
  if (nextElement) {
    store.actions.upsertElement(nextElement, selection.sectionId);
  }
}

function applyResponsiveStyles(node, styles, device) {
  var styleMap = styles && (styles[device] || styles.desktop) ? (styles[device] || styles.desktop) : {};
  [
    "display", "color", "backgroundColor", "fontFamily", "fontSize", "fontWeight", "fontStyle", "letterSpacing", "lineHeight", "textAlign", "textTransform", "textDecoration",
    "padding", "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "margin", "marginTop", "marginRight", "marginBottom", "marginLeft",
    "width", "height", "maxWidth", "minHeight", "borderRadius", "borderColor", "borderWidth", "borderStyle", "boxShadow",
    "backgroundImage", "backgroundSize", "backgroundPosition", "backgroundRepeat", "opacity", "gap", "justifyContent", "alignItems", "gridTemplateColumns", "objectFit",
    "transition", "transform", "filter", "overflow", "animation"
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
      node.innerHTML = element.content.text;
    }
    if (element.type === "link") {
      if (typeof element.content.text === "string") {
        node.innerHTML = element.content.text;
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
    ".builder-preview-section-node.is-builder-hovered { outline-color: rgba(96, 165, 250, 0.95); box-shadow: 0 0 0 9999px rgba(96, 165, 250, 0.03) inset; }",
    ".builder-preview-section-node.is-builder-selected { outline-color: #3b82f6; box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.16); }",
    ".builder-preview-section-node.is-builder-drop-target { outline-color: #3b82f6; box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.18); }",
    ".builder-preview-section-node.is-builder-locked { cursor: not-allowed !important; }",
    ".builder-preview-section-node .builder-preview-section-node { outline: 0 !important; box-shadow: none !important; }",
    ".builder-preview-inline-editing { outline: 2px solid #3b82f6 !important; outline-offset: 6px !important; box-shadow: 0 0 0 6px rgba(59, 130, 246, 0.14) !important; }",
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
  var scale = frameRect.width / (dom.previewFrame.clientWidth || frameRect.width || 1);
  var left = frameRect.left + (nodeRect.left * scale) + (nodeRect.width * scale / 2);
  var top = frameRect.top + (nodeRect.top * scale) - 12;
  dom.selectionToolbar.style.left = Math.round(left - viewportRect.left) + "px";
  dom.selectionToolbar.style.top = Math.max(16, Math.round(top - viewportRect.top)) + "px";
  dom.selectionToolbar.style.bottom = "auto";
  dom.selectionToolbar.style.transform = "translate(-50%, -100%)";
}

function positionOverlayBox(box, dom, node) {
  if (!box || !node || !dom.previewFrame) {
    return;
  }
  applyOverlayRect(box, getOverlayRect(dom, node));
}

function hideOverlayBox(box) {
  if (!box) {
    return;
  }
  box.hidden = true;
  box.style.left = "";
  box.style.top = "";
  box.style.width = "";
  box.style.height = "";
}

function hideGuides(dom) {
  if (dom.verticalGuide) {
    dom.verticalGuide.hidden = true;
  }
  if (dom.horizontalGuide) {
    dom.horizontalGuide.hidden = true;
  }
  if (dom.verticalGuideLabel) {
    dom.verticalGuideLabel.hidden = true;
  }
  if (dom.horizontalGuideLabel) {
    dom.horizontalGuideLabel.hidden = true;
  }
}

function getOverlayRect(dom, node) {
  if (!node || !dom.previewFrame) {
    return null;
  }
  var frameRect = dom.previewFrame.getBoundingClientRect();
  var rect = node.getBoundingClientRect();
  var viewportRect = dom.previewViewport ? dom.previewViewport.getBoundingClientRect() : frameRect;
  var scale = frameRect.width / (dom.previewFrame.clientWidth || frameRect.width || 1);
  return {
    left: Math.round(frameRect.left + (rect.left * scale) - viewportRect.left),
    top: Math.round(frameRect.top + (rect.top * scale) - viewportRect.top),
    width: Math.round(rect.width * scale),
    height: Math.round(rect.height * scale),
    right: Math.round(frameRect.left + (rect.right * scale) - viewportRect.left),
    bottom: Math.round(frameRect.top + (rect.bottom * scale) - viewportRect.top),
    centerX: Math.round(frameRect.left + (rect.left * scale) + (rect.width * scale / 2) - viewportRect.left),
    centerY: Math.round(frameRect.top + (rect.top * scale) + (rect.height * scale / 2) - viewportRect.top),
  };
}

function getViewportOverlayRect(dom) {
  if (!dom.previewViewport) {
    return { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0, centerX: 0, centerY: 0 };
  }
  return {
    left: 0,
    top: 0,
    width: dom.previewViewport.clientWidth,
    height: dom.previewViewport.clientHeight,
    right: dom.previewViewport.clientWidth,
    bottom: dom.previewViewport.clientHeight,
    centerX: Math.round(dom.previewViewport.clientWidth / 2),
    centerY: Math.round(dom.previewViewport.clientHeight / 2),
  };
}

function getGroupOverlayRect(dom, layers) {
  if (!layers.length) {
    return null;
  }
  var bounds = layers.reduce(function (accumulator, layer) {
    var rect = getOverlayRect(dom, layer.node);
    if (!rect) {
      return accumulator;
    }
    if (!accumulator) {
      return {
        left: rect.left,
        top: rect.top,
        right: rect.right,
        bottom: rect.bottom,
      };
    }
    accumulator.left = Math.min(accumulator.left, rect.left);
    accumulator.top = Math.min(accumulator.top, rect.top);
    accumulator.right = Math.max(accumulator.right, rect.right);
    accumulator.bottom = Math.max(accumulator.bottom, rect.bottom);
    return accumulator;
  }, null);
  if (!bounds) {
    return null;
  }
  return {
    left: bounds.left,
    top: bounds.top,
    width: Math.max(0, bounds.right - bounds.left),
    height: Math.max(0, bounds.bottom - bounds.top),
    right: bounds.right,
    bottom: bounds.bottom,
    centerX: Math.round(bounds.left + ((bounds.right - bounds.left) / 2)),
    centerY: Math.round(bounds.top + ((bounds.bottom - bounds.top) / 2)),
  };
}

function applyOverlayRect(box, rect) {
  if (!box || !rect) {
    return;
  }
  box.hidden = false;
  box.style.left = rect.left + "px";
  box.style.top = rect.top + "px";
  box.style.width = rect.width + "px";
  box.style.height = rect.height + "px";
}

function formatPixels(value) {
  return Math.round(value) + " px";
}

function computeGuideData(dom, activeRect, siblingRects) {
  if (!activeRect) {
    return null;
  }
  var viewportRect = getViewportOverlayRect(dom);
  var threshold = 12;
  var bestVertical = null;
  var bestHorizontal = null;
  var equalSpacing = null;

  function registerGuide(axis, candidate) {
    if (!candidate || Math.abs(candidate.delta) > threshold) {
      return;
    }
    if (axis === "vertical") {
      if (!bestVertical || Math.abs(candidate.delta) < Math.abs(bestVertical.delta)) {
        bestVertical = candidate;
      }
      return;
    }
    if (!bestHorizontal || Math.abs(candidate.delta) < Math.abs(bestHorizontal.delta)) {
      bestHorizontal = candidate;
    }
  }

  registerGuide("vertical", {
    position: viewportRect.centerX,
    delta: activeRect.centerX - viewportRect.centerX,
    label: "Center",
  });
  registerGuide("horizontal", {
    position: viewportRect.centerY,
    delta: activeRect.centerY - viewportRect.centerY,
    label: "Center",
  });

  registerGuide("vertical", {
    position: viewportRect.left + 32,
    delta: activeRect.left - (viewportRect.left + 32),
    label: formatPixels(activeRect.left - viewportRect.left),
  });
  registerGuide("vertical", {
    position: viewportRect.right - 32,
    delta: activeRect.right - (viewportRect.right - 32),
    label: formatPixels(viewportRect.right - activeRect.right),
  });

  siblingRects.forEach(function (siblingRect) {
    registerGuide("vertical", {
      position: siblingRect.left,
      delta: activeRect.left - siblingRect.left,
      label: "Edge",
    });
    registerGuide("vertical", {
      position: siblingRect.centerX,
      delta: activeRect.centerX - siblingRect.centerX,
      label: "Align",
    });
    registerGuide("vertical", {
      position: siblingRect.right,
      delta: activeRect.right - siblingRect.right,
      label: "Edge",
    });
    registerGuide("horizontal", {
      position: siblingRect.top,
      delta: activeRect.top - siblingRect.top,
      label: "Align",
    });
    registerGuide("horizontal", {
      position: siblingRect.centerY,
      delta: activeRect.centerY - siblingRect.centerY,
      label: "Center",
    });
    registerGuide("horizontal", {
      position: siblingRect.bottom,
      delta: activeRect.bottom - siblingRect.bottom,
      label: "Align",
    });
  });

  var orderedSiblings = siblingRects.slice().sort(function (left, right) {
    return left.top - right.top;
  });
  orderedSiblings.forEach(function (rect, index) {
    var next = orderedSiblings[index + 1];
    if (!next) {
      return;
    }
    var gap = next.top - rect.bottom;
    var activeGapTop = activeRect.top - rect.bottom;
    var activeGapBottom = next.top - activeRect.bottom;
    if (Math.abs(activeGapTop - activeGapBottom) <= 8 && Math.abs(activeGapTop) <= 96) {
      equalSpacing = {
        label: "= " + formatPixels(Math.max(0, activeGapTop)),
        position: Math.round((rect.bottom + next.top) / 2),
      };
    }
    if (Math.abs(gap - activeGapTop) <= 8 && Math.abs(gap) <= 96) {
      equalSpacing = {
        label: "= " + formatPixels(Math.max(0, gap)),
        position: Math.round((rect.bottom + activeRect.top) / 2),
      };
    }
  });

  return {
    vertical: bestVertical,
    horizontal: bestHorizontal,
    equalSpacing: equalSpacing,
  };
}

function updateSelectionMetrics(dom, rect) {
  if (dom.selectionSize) {
    dom.selectionSize.hidden = !rect;
    dom.selectionSize.textContent = rect ? (Math.round(rect.width) + " x " + Math.round(rect.height)) : "";
  }
  if (dom.selectionPosition) {
    dom.selectionPosition.hidden = !rect;
    dom.selectionPosition.textContent = rect ? ("X " + Math.round(rect.left) + "  Y " + Math.round(rect.top)) : "";
  }
}

function showGuides(dom, rect, guideData) {
  if (!rect || !dom.previewFrame) {
    hideGuides(dom);
    return;
  }
  if (dom.verticalGuide && guideData && guideData.vertical) {
    dom.verticalGuide.hidden = false;
    dom.verticalGuide.style.left = guideData.vertical.position + "px";
  } else if (dom.verticalGuide) {
    dom.verticalGuide.hidden = true;
  }
  if (dom.horizontalGuide && guideData && guideData.horizontal) {
    dom.horizontalGuide.hidden = false;
    dom.horizontalGuide.style.top = guideData.horizontal.position + "px";
  } else if (dom.horizontalGuide) {
    dom.horizontalGuide.hidden = true;
  }
  if (dom.verticalGuideLabel) {
    dom.verticalGuideLabel.hidden = !(guideData && guideData.vertical);
    dom.verticalGuideLabel.textContent = guideData && guideData.vertical ? guideData.vertical.label : "";
  }
  if (dom.horizontalGuideLabel) {
    dom.horizontalGuideLabel.hidden = !(guideData && guideData.horizontal);
    dom.horizontalGuideLabel.textContent = guideData && guideData.equalSpacing ? guideData.equalSpacing.label : (guideData && guideData.horizontal ? guideData.horizontal.label : "");
    if (!dom.horizontalGuideLabel.hidden && guideData && guideData.equalSpacing) {
      dom.horizontalGuideLabel.style.top = Math.max(12, guideData.equalSpacing.position - 18) + "px";
    } else if (dom.horizontalGuideLabel) {
      dom.horizontalGuideLabel.style.top = "";
    }
  }
}

function highlightSelectedSection(previewState, state) {
  var groupIds = state.ui.selection && Array.isArray(state.ui.selection.groupIds) ? state.ui.selection.groupIds : [];
  previewState.layers.forEach(function (layer) {
    var isSelected = groupIds.indexOf(layer.sectionId) >= 0;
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

function positionInlineToolbar(dom, node) {
  if (!dom.inlineToolbar || !node || !dom.previewFrame) {
    return;
  }
  var frameRect = dom.previewFrame.getBoundingClientRect();
  var rect = node.getBoundingClientRect();
  var viewportRect = dom.previewViewport ? dom.previewViewport.getBoundingClientRect() : frameRect;
  var scale = frameRect.width / (dom.previewFrame.clientWidth || frameRect.width || 1);
  dom.inlineToolbar.hidden = false;
  dom.inlineToolbar.style.left = Math.round(frameRect.left + (rect.left * scale) + (rect.width * scale / 2) - viewportRect.left) + "px";
  dom.inlineToolbar.style.top = Math.max(20, Math.round(frameRect.top + (rect.top * scale) - viewportRect.top - 46)) + "px";
}

function hideInlineToolbar(dom) {
  if (dom.inlineToolbar) {
    dom.inlineToolbar.hidden = true;
  }
}

function commitInlineEditing(previewDocument, store, state, editingState, dom) {
  if (!editingState || !editingState.node) {
    return;
  }
  var editable = editingState.node;
  editable.removeAttribute("contenteditable");
  editable.removeAttribute("data-builder-inline-editable");
  editable.classList.remove("builder-preview-inline-editing");
  updateElementFromNode(previewDocument, store, state, editable, editingState.sectionNode, editingState.title);
  store.actions.pushHistorySnapshot();
  store.actions.setFeedback("Text updated.");
  hideInlineToolbar(dom);
}

function cancelInlineEditing(editingState, dom) {
  if (!editingState || !editingState.node) {
    return;
  }
  editingState.node.innerHTML = editingState.originalHTML;
  editingState.node.removeAttribute("contenteditable");
  editingState.node.removeAttribute("data-builder-inline-editable");
  editingState.node.classList.remove("builder-preview-inline-editing");
  hideInlineToolbar(dom);
}

function activateInlineTextEditing(previewDocument, store, state, layer, dom, previewState, preferredNode) {
  if (!layer || !layer.node) {
    return;
  }
  if (previewState.inlineEditing) {
    cancelInlineEditing(previewState.inlineEditing, dom);
    previewState.inlineEditing = null;
  }
  var editable = preferredNode && preferredNode.matches && preferredNode.matches("[data-cms-editable], h1, h2, h3, p, span, a, button")
    ? preferredNode
    : layer.node.querySelector("[data-cms-editable], h1, h2, h3, p, span, a, button");
  if (!editable) {
    return;
  }
  editable.setAttribute("contenteditable", "true");
  editable.setAttribute("data-builder-inline-editable", "true");
  editable.classList.add("builder-preview-inline-editing");
  editable.focus();
  positionInlineToolbar(dom, editable);
  previewState.inlineEditing = {
    node: editable,
    originalHTML: editable.innerHTML,
    sectionNode: layer.node,
    title: layer.title,
  };

  var selection = previewDocument.getSelection ? previewDocument.getSelection() : null;
  if (selection && previewDocument.createRange) {
    var range = previewDocument.createRange();
    range.selectNodeContents(editable);
    range.collapse(false);
    selection.removeAllRanges();
    selection.addRange(range);
  }

  function handleKeydown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      commitInlineEditing(previewDocument, store, store.getState(), previewState.inlineEditing, dom);
      previewState.inlineEditing = null;
    }
    if (event.key === "Escape") {
      event.preventDefault();
      cancelInlineEditing(previewState.inlineEditing, dom);
      previewState.inlineEditing = null;
      store.actions.setFeedback("Text editing canceled.");
    }
  }

  function commitOnBlur() {
    if (!previewState.inlineEditing) {
      return;
    }
    commitInlineEditing(previewDocument, store, store.getState(), previewState.inlineEditing, dom);
    previewState.inlineEditing = null;
    editable.removeEventListener("blur", commitOnBlur);
    editable.removeEventListener("keydown", handleKeydown);
  }

  editable.addEventListener("blur", commitOnBlur);
  editable.addEventListener("keydown", handleKeydown);
}

function getDropPosition(targetNode, clientY) {
  var rect = targetNode.getBoundingClientRect();
  return clientY < rect.top + rect.height / 2 ? "before" : "after";
}

function setDropIndicator(dom, node, position) {
  if (!dom.dropIndicator || !node || !dom.previewFrame) {
    return;
  }
  dom.dropIndicator.hidden = false;
  var rect = getOverlayRect(dom, node);
  if (!rect) {
    return;
  }
  var indicatorTop = position === "before" ? rect.top : rect.bottom;
  dom.dropIndicator.style.top = Math.round(indicatorTop) + "px";
  dom.dropIndicator.style.left = Math.max(24, rect.left + 12) + "px";
  dom.dropIndicator.style.right = Math.max(24, (dom.previewViewport ? dom.previewViewport.clientWidth : 0) - rect.right + 12) + "px";
}

function autoScrollViewport(dom, clientX, clientY) {
  if (!dom.previewViewport) {
    return;
  }
  var rect = dom.previewViewport.getBoundingClientRect();
  var edge = 72;
  if (clientY < rect.top + edge) {
    dom.previewViewport.scrollTop -= 22;
  } else if (clientY > rect.bottom - edge) {
    dom.previewViewport.scrollTop += 22;
  }
  if (clientX < rect.left + edge) {
    dom.previewViewport.scrollLeft -= 22;
  } else if (clientX > rect.right - edge) {
    dom.previewViewport.scrollLeft += 22;
  }
}

function showContextMenu(dom, x, y) {
  if (!dom.contextMenu || !dom.previewViewport) {
    return;
  }
  var maxLeft = Math.max(16, dom.previewViewport.clientWidth - 220);
  var maxTop = Math.max(16, dom.previewViewport.clientHeight - 260);
  dom.contextMenu.hidden = false;
  dom.contextMenu.style.left = Math.round(Math.min(Math.max(16, x), maxLeft)) + "px";
  dom.contextMenu.style.top = Math.round(Math.min(Math.max(16, y), maxTop)) + "px";
}

function hideContextMenu(dom) {
  if (!dom.contextMenu) {
    return;
  }
  dom.contextMenu.hidden = true;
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
    hoveredSectionId: "",
    resizeBinding: null,
    panBinding: null,
    inlineEditing: null,
    loadToken: 0,
  };

  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }

  function getCurrentScale() {
    var currentZoom = store.getState().ui.currentZoom;
    if (currentZoom === "fit") {
      var state = store.getState();
      var baseWidth = state.ui.currentDevice === "tablet" ? 768 : state.ui.currentDevice === "mobile" ? 390 : 1280;
      return dom.previewViewport ? clamp((dom.previewViewport.clientWidth - 72) / baseWidth, 0.35, 1.5) : 1;
    }
    var parsed = parseFloat(currentZoom || "1");
    return Number.isFinite(parsed) ? parsed : 1;
  }

  function adjustZoom(delta) {
    var nextZoom = clamp(getCurrentScale() + delta, 0.35, 2);
    store.actions.setZoom(String(nextZoom.toFixed(2)));
  }

  function stopPreviewPan() {
    if (!previewState.panBinding) {
      return;
    }
    window.removeEventListener("pointermove", previewState.panBinding.onMove);
    window.removeEventListener("pointerup", previewState.panBinding.onUp);
    previewState.panBinding = null;
    dom.root.classList.remove("is-builder-panning");
  }

  function startPreviewPan(event) {
    if (!dom.previewViewport) {
      return;
    }
    stopPreviewPan();
    var startX = event.clientX;
    var startY = event.clientY;
    var initialLeft = dom.previewViewport.scrollLeft;
    var initialTop = dom.previewViewport.scrollTop;
    dom.root.classList.add("is-builder-panning");
    previewState.panBinding = {
      onMove: function onMove(moveEvent) {
        dom.previewViewport.scrollLeft = initialLeft - (moveEvent.clientX - startX);
        dom.previewViewport.scrollTop = initialTop - (moveEvent.clientY - startY);
      },
      onUp: function onUp() {
        stopPreviewPan();
      },
    };
    window.addEventListener("pointermove", previewState.panBinding.onMove);
    window.addEventListener("pointerup", previewState.panBinding.onUp);
  }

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
    hideGuides(dom);
  }

  function syncSelectionBox(state) {
    var groupIds = state.ui.selection && Array.isArray(state.ui.selection.groupIds) ? state.ui.selection.groupIds : [];
    var selectedLayers = previewState.layers.filter(function (layer) {
      return groupIds.indexOf(layer.sectionId) >= 0;
    });
    var selectedLayer = previewState.layers.find(function (layer) {
      return layer.sectionId === state.ui.selection.sectionId;
    }) || selectedLayers[0];
    if (!selectedLayer) {
      hideOverlayBox(dom.selectionBox);
      updateSelectionMetrics(dom, null);
      hideGuides(dom);
      return;
    }
    var rect = groupIds.length > 1 ? getGroupOverlayRect(dom, selectedLayers) : getOverlayRect(dom, selectedLayer.node);
    applyOverlayRect(dom.selectionBox, rect);
    if (dom.selectionBoxLabel) {
      dom.selectionBoxLabel.textContent = groupIds.length > 1 ? (groupIds.length + " sections") : (selectedLayer.title || "Section");
    }
    updateSelectionMetrics(dom, rect);
    var siblingRects = previewState.layers
      .filter(function (layer) {
        return groupIds.indexOf(layer.sectionId) < 0;
      })
      .map(function (layer) {
        return getOverlayRect(dom, layer.node);
      })
      .filter(Boolean);
    var guideData = computeGuideData(dom, rect, siblingRects);
    showGuides(dom, rect, guideData);
    if (dom.selectionBox) {
      dom.selectionBox.classList.toggle("is-group-selection", groupIds.length > 1);
    }
    dom.resizeHandles.forEach(function (handle) {
      handle.hidden = groupIds.length > 1;
    });
  }

  function syncHoverBox() {
    var hoveredLayer = previewState.layers.find(function (layer) {
      return layer.sectionId === previewState.hoveredSectionId;
    });
    if (!hoveredLayer || hoveredLayer.sectionId === store.getState().ui.selection.sectionId) {
      hideOverlayBox(dom.hoverBox);
      return;
    }
    positionOverlayBox(dom.hoverBox, dom, hoveredLayer.node);
  }

  function syncLayerSelection() {
    var state = store.getState();
    var groupIds = state.ui.selection && Array.isArray(state.ui.selection.groupIds) ? state.ui.selection.groupIds : [];
    var selectedLayers = previewState.layers.filter(function (layer) {
      return groupIds.indexOf(layer.sectionId) >= 0;
    });
    highlightSelectedSection(previewState, state);
    var selectedLayer = previewState.layers.find(function (layer) {
      return layer.sectionId === state.ui.selection.sectionId;
    });
    if (selectedLayer) {
      if (groupIds.length > 1) {
        var groupRect = getGroupOverlayRect(dom, selectedLayers);
        if (dom.selectionToolbar && groupRect) {
          dom.selectionToolbar.style.left = Math.round(groupRect.left + (groupRect.width / 2)) + "px";
          dom.selectionToolbar.style.top = Math.max(16, groupRect.top - 12) + "px";
          dom.selectionToolbar.style.bottom = "auto";
          dom.selectionToolbar.style.transform = "translate(-50%, -100%)";
        }
      } else {
        updateSelectionToolbarPosition(dom, selectedLayer.node);
      }
      mapSelectionToElement(state, previewState, store);
    }
    syncSelectionBox(state);
    syncHoverBox();
  }

  function syncPreviewWithState() {
    var state = store.getState();
    if (previewState.window && previewState.window.__goldAuraPageBuilderRuntime && typeof previewState.window.__goldAuraPageBuilderRuntime.render === "function") {
      previewState.window.__goldAuraPageBuilderRuntime.render(cloneValue(state.builderState.data));
    }
    previewState.layers = collectPreviewLayers(previewState.document);
    if (!(state.builderState.data.sections || []).length && previewState.layers.length) {
      store.actions.syncSectionsFromPreview(createSerializablePreviewLayers(previewState.layers));
      state = store.getState();
    }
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

  function bindInlineToolbar() {
    dom.inlineToolbarButtons.forEach(function (button) {
      if (button.dataset.bound === "true") {
        return;
      }
      button.dataset.bound = "true";
      button.addEventListener("mousedown", function (event) {
        event.preventDefault();
      });
      button.addEventListener("click", function () {
        if (!previewState.document) {
          return;
        }
        if (!previewState.inlineEditing || !previewState.inlineEditing.node) {
          return;
        }
        var command = button.getAttribute("data-builder-inline-command");
        if (command === "createLink") {
          var url = window.prompt("Link URL", "https://");
          if (!url) {
            return;
          }
          previewState.document.execCommand(command, false, url);
          return;
        }
        previewState.document.execCommand(command, false, null);
      });
    });
  }

  function bindResizeHandles() {
    dom.resizeHandles.forEach(function (handle) {
      if (handle.dataset.bound === "true") {
        return;
      }
      handle.dataset.bound = "true";
      handle.addEventListener("pointerdown", function (event) {
        var state = store.getState();
        var elementIndex = state.ui.selection && typeof state.ui.selection.elementIndex === "number" ? state.ui.selection.elementIndex : -1;
        var layer = previewState.layers.find(function (item) {
          return item.sectionId === state.ui.selection.sectionId;
        });
        if (elementIndex < 0 || !layer || !layer.node) {
          return;
        }
        event.preventDefault();
        dom.root.classList.add("is-builder-resizing");
        var startX = event.clientX;
        var startY = event.clientY;
        var rect = layer.node.getBoundingClientRect();
        var startWidth = rect.width;
        var startHeight = rect.height;
        var direction = handle.getAttribute("data-builder-resize-handle") || "se";
        var frameRect = dom.previewFrame.getBoundingClientRect();
        var scale = frameRect.width / (dom.previewFrame.clientWidth || frameRect.width || 1);
        previewState.resizeBinding = {
          direction: direction,
          startX: startX,
          startY: startY,
          width: startWidth,
          height: startHeight,
        };

        function onMove(moveEvent) {
          if (!previewState.resizeBinding) {
            return;
          }
          var deltaX = (moveEvent.clientX - startX) / scale;
          var deltaY = (moveEvent.clientY - startY) / scale;
          var nextWidth = Math.max(120, startWidth + (direction.indexOf("w") >= 0 ? -deltaX : deltaX));
          var nextHeight = Math.max(80, startHeight + (direction.indexOf("n") >= 0 ? -deltaY : deltaY));
          nextWidth = Math.round(nextWidth / 8) * 8;
          nextHeight = Math.round(nextHeight / 8) * 8;
          store.actions.updateSelectedElementStyle("width", Math.round(nextWidth) + "px", state.ui.currentDevice);
          store.actions.updateSelectedElementStyle("minHeight", Math.round(nextHeight) + "px", state.ui.currentDevice);
        }

        function onUp() {
          previewState.resizeBinding = null;
          dom.root.classList.remove("is-builder-resizing");
          store.actions.pushHistorySnapshot();
          window.removeEventListener("pointermove", onMove);
          window.removeEventListener("pointerup", onUp);
        }

        window.addEventListener("pointermove", onMove);
        window.addEventListener("pointerup", onUp);
      });
    });
  }

  function instrumentPreview() {
    if (!previewState.document) {
      return;
    }
    ensurePreviewStyles(previewState.document);
    bindInlineToolbar();
    bindResizeHandles();
    previewState.layers = collectPreviewLayers(previewState.document);

    previewState.layers.forEach(function (layer) {
      layer.node.classList.add("builder-preview-section-node");
      layer.node.setAttribute("draggable", "true");
      if (layer.node.dataset.builderModularBound === "true") {
        return;
      }
      layer.node.dataset.builderModularBound = "true";

      layer.node.addEventListener("mouseenter", function () {
        previewState.hoveredSectionId = layer.sectionId;
        layer.node.classList.add("is-builder-hovered");
        updateSelectionToolbarPosition(dom, layer.node);
        syncHoverBox();
      });

      layer.node.addEventListener("mouseleave", function () {
        previewState.hoveredSectionId = "";
        layer.node.classList.remove("is-builder-hovered");
        syncHoverBox();
      });

      layer.node.addEventListener("click", function (event) {
        hideContextMenu(dom);
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          store.actions.setFeedback("This section is locked. Unlock it from Layers to move or delete it.");
        }
        var nestedNode = resolveSelectableNode(event.target, layer.node);
        if (event.shiftKey) {
          store.actions.toggleSelectionGroup(layer.sectionId, -1);
        } else {
          var didSelectNested = false;
          if (nestedNode) {
            didSelectNested = selectNestedElement(store, store.getState(), layer.sectionId, nestedNode, layer.node, layer.title);
          }
          if (!didSelectNested) {
            store.actions.setSelection(layer.sectionId);
          }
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
        var nestedNode = resolveSelectableNode(event.target, layer.node);
        if (nestedNode && isElementSelectionCandidate(nestedNode)) {
          selectNestedElement(store, store.getState(), layer.sectionId, nestedNode, layer.node, layer.title);
        }
        activateInlineTextEditing(previewState.document, store, store.getState(), layer, dom, previewState, nestedNode);
      });

      layer.node.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        var nestedNode = resolveSelectableNode(event.target, layer.node);
        if (!nestedNode || !selectNestedElement(store, store.getState(), layer.sectionId, nestedNode, layer.node, layer.title)) {
          store.actions.setSelection(layer.sectionId);
        }
        var viewportRect = dom.previewViewport ? dom.previewViewport.getBoundingClientRect() : { left: 0, top: 0 };
        showContextMenu(dom, event.clientX - viewportRect.left, event.clientY - viewportRect.top);
      });

      layer.node.addEventListener("dragstart", function (event) {
        if (getLockedSections(store.getState()).indexOf(layer.sectionId) >= 0) {
          event.preventDefault();
          store.actions.setFeedback("Unlock this section before dragging it.");
          return;
        }
        previewState.dragSectionId = layer.sectionId;
        dom.root.classList.add("is-builder-dragging");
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
        autoScrollViewport(dom, event.clientX, event.clientY);
        previewState.dropTargetSectionId = layer.sectionId;
        previewState.dropPosition = getDropPosition(layer.node, event.clientY);
        layer.node.classList.add("is-builder-drop-target");
        setDropIndicator(dom, layer.node, previewState.dropPosition);
        showGuides(dom, getOverlayRect(dom, layer.node), computeGuideData(dom, getOverlayRect(dom, layer.node), previewState.layers.filter(function (item) {
          return item.sectionId !== layer.sectionId;
        }).map(function (item) {
          return getOverlayRect(dom, item.node);
        }).filter(Boolean)));
      });

      layer.node.addEventListener("dragleave", function () {
        layer.node.classList.remove("is-builder-drop-target");
        hideGuides(dom);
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
        var reusableId = event.dataTransfer ? event.dataTransfer.getData("application/x-builder-reusable") : "";
        var assetPath = event.dataTransfer ? event.dataTransfer.getData("application/x-builder-asset") : "";
        if (assetPath) {
          var nestedNode = resolveSelectableNode(event.target, layer.node);
          if (nestedNode && nestedNode.tagName === "IMG") {
            selectNestedElement(store, store.getState(), layer.sectionId, nestedNode, layer.node, layer.title);
          } else {
            store.actions.setSelection(layer.sectionId);
          }
          store.actions.applyAssetToSelection(assetPath);
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Asset dropped into the canvas.");
          syncPreviewWithState();
          resetDropIndicator();
          return;
        }
        if (reusableId) {
          store.actions.insertReusableComponent(reusableId, layer.sectionId, previewState.dropPosition);
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Reusable section inserted into the canvas.");
          syncPreviewWithState();
          resetDropIndicator();
          return;
        }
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
      previewState.document.addEventListener("wheel", function (event) {
        if (event.target && (event.target.closest("input, textarea, select") || event.target.isContentEditable)) {
          return;
        }
        event.preventDefault();
        adjustZoom(event.deltaY < 0 ? 0.08 : -0.08);
      }, { passive: false });
      previewState.document.addEventListener("mousedown", function (event) {
        if (event.button === 1 || (event.button === 0 && dom.root.classList.contains("is-builder-space-mode"))) {
          event.preventDefault();
          startPreviewPan(event);
        }
      });
      previewState.document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
          if (previewState.inlineEditing) {
            cancelInlineEditing(previewState.inlineEditing, dom);
            previewState.inlineEditing = null;
            store.actions.setFeedback("Text editing canceled.");
            return;
          }
          store.actions.clearSelection();
          hideInlineToolbar(dom);
          hideContextMenu(dom);
        }
      });
      previewState.document.addEventListener("click", function (event) {
        if (!event.target.closest("[data-cms-section-id], [data-builder-section-id], section, header, footer, article")) {
          store.actions.clearSelection();
          hideContextMenu(dom);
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

  function injectPreviewBase(html, url) {
    var baseHref = "";
    try {
      baseHref = new URL(url, window.location.origin).origin + "/";
    } catch (_error) {
      baseHref = window.location.origin + "/";
    }
    var baseTag = '<base href="' + baseHref + '">';
    if (/<head[^>]*>/i.test(html)) {
      return html.replace(/<head([^>]*)>/i, function (_match, attrs) {
        return "<head" + attrs + ">" + baseTag;
      });
    }
    return "<head>" + baseTag + "</head>" + html;
  }

  function loadPreviewIntoFrame(url) {
    if (!dom.previewFrame || !url) {
      return;
    }
    previewState.loadToken += 1;
    var token = previewState.loadToken;
    var previewUrl = withPreviewCacheBust(url);
    store.actions.setPreviewLoading(true);
    fetch(previewUrl, {
      credentials: "same-origin",
      headers: {
        "X-Requested-With": "XMLHttpRequest",
      },
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Preview request failed");
        }
        return response.text();
      })
      .then(function (html) {
        if (token !== previewState.loadToken) {
          return;
        }
        if (!(store.getState().builderState.data.sections || []).length) {
          try {
            var parser = new DOMParser();
            var parsedDocument = parser.parseFromString(html, "text/html");
            var parsedLayers = collectPreviewLayers(parsedDocument);
            if (parsedLayers.length) {
              store.actions.syncSectionsFromPreview(createSerializablePreviewLayers(parsedLayers));
            }
          } catch (_error) {
            // Keep the live preview usable even if structural parsing fails.
          }
        }
        dom.previewFrame.removeAttribute("src");
        dom.previewFrame.srcdoc = injectPreviewBase(html, previewUrl);
      })
      .catch(function () {
        if (token !== previewState.loadToken) {
          return;
        }
        dom.previewFrame.removeAttribute("srcdoc");
        dom.previewFrame.src = previewUrl;
      });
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
          autoScrollViewport(dom, event.clientX, event.clientY);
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
          var reusableId = event.dataTransfer ? event.dataTransfer.getData("application/x-builder-reusable") : "";
          var assetPath = event.dataTransfer ? event.dataTransfer.getData("application/x-builder-asset") : "";
          if (assetPath) {
            var currentState = store.getState();
            if (currentState.ui.selection.sectionId) {
              store.actions.applyAssetToSelection(assetPath);
              store.actions.pushHistorySnapshot();
              store.actions.setFeedback("Asset dropped into the canvas.");
              syncPreviewWithState();
            } else {
              store.actions.setFeedback("Select a section before dropping an asset onto the canvas.");
            }
            resetDropIndicator();
            return;
          }
          if (reusableId) {
            var reusableState = store.getState();
            store.actions.insertReusableComponent(reusableId, reusableState.ui.selection.sectionId || "", reusableState.ui.selection.sectionId ? "after" : "append");
            store.actions.pushHistorySnapshot();
            store.actions.setFeedback("Reusable section inserted into the page.");
            syncPreviewWithState();
            resetDropIndicator();
            return;
          }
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
        dom.root.classList.remove("is-builder-dragging");
        resetDropIndicator();
      });

      document.addEventListener("mouseup", function () {
        stopPreviewPan();
      });

      document.addEventListener("keydown", function (event) {
        if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && !(event.target && (event.target.closest("input, textarea, select") || event.target.isContentEditable))) {
          event.preventDefault();
          store.actions.setQuickInsertOpen(true);
          if (dom.quickInsertSearch) {
            window.setTimeout(function () {
              dom.quickInsertSearch.focus();
            }, 0);
          }
        } else if (event.key === "Escape") {
          store.actions.setQuickInsertOpen(false);
        }
      });

      if (dom.quickInsertSearch) {
        dom.quickInsertSearch.addEventListener("input", function () {
          store.actions.setQuickInsertQuery(dom.quickInsertSearch.value || "");
        });
        dom.quickInsertSearch.addEventListener("keydown", function (event) {
          if (event.key === "Escape") {
            event.preventDefault();
            store.actions.setQuickInsertOpen(false);
            return;
          }
          if (event.key === "Enter" && dom.quickInsertResults) {
            var firstResult = dom.quickInsertResults.querySelector("[data-quick-insert-component]");
            if (firstResult) {
              event.preventDefault();
              var state = store.getState();
              store.actions.insertSectionFromComponent(firstResult.getAttribute("data-quick-insert-component") || "", state.ui.selection.sectionId || "", state.ui.selection.sectionId ? "after" : "append");
              store.actions.pushHistorySnapshot();
              store.actions.setQuickInsertOpen(false);
              store.actions.setFeedback("Component inserted from quick insert.");
            }
          }
        });
      }

      if (dom.quickInsertResults) {
        dom.quickInsertResults.addEventListener("click", function (event) {
          var button = event.target.closest("[data-quick-insert-component]");
          if (!button) {
            return;
          }
          var state = store.getState();
          store.actions.insertSectionFromComponent(button.getAttribute("data-quick-insert-component") || "", state.ui.selection.sectionId || "", state.ui.selection.sectionId ? "after" : "append");
          store.actions.pushHistorySnapshot();
          store.actions.setQuickInsertOpen(false);
          store.actions.setFeedback("Component inserted from quick insert.");
        });
      }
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
          var baseWidth = state.ui.currentDevice === "tablet" ? 768 : state.ui.currentDevice === "mobile" ? 390 : 1280;
          var fitScale = dom.previewViewport ? Math.min((dom.previewViewport.clientWidth - 72) / baseWidth, 1) : 1;
          dom.previewDevice.style.setProperty("--builder-preview-scale", String(Math.max(0.35, fitScale)));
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

      if (dom.quickInsert) {
        dom.quickInsert.hidden = !state.ui.quickInsertOpen;
        dom.quickInsert.setAttribute("aria-hidden", state.ui.quickInsertOpen ? "false" : "true");
      }
      if (dom.quickInsertResults) {
        var query = String(state.ui.quickInsertQuery || "").toLowerCase().trim();
        var results = (state.collections.components || []).filter(function (component) {
          if (!query) {
            return true;
          }
          return [component.name, component.category, component.description].some(function (value) {
            return String(value || "").toLowerCase().indexOf(query) >= 0;
          });
        }).slice(0, 10);
        dom.quickInsertResults.innerHTML = results.length
          ? results.map(function (component) {
              return [
                '<button type="button" class="builder-command-result" data-quick-insert-component="' + component.key + '">',
                '<span class="builder-command-result__icon"><i class="bi ' + (component.icon || "bi-square") + '"></i></span>',
                '<span class="builder-command-result__copy"><strong>' + component.name + "</strong><small>" + component.category + "</small></span>",
                '<span class="builder-command-result__hint">Insert</span>',
                "</button>",
              ].join("");
            }).join("")
          : '<div class="builder-empty-card builder-empty-card--compact"><h4>No insert results</h4><p>Try another keyword or open the full component library.</p></div>';
      }

      if (reason === "data:page-payload" || reason === "mount") {
        if (dom.previewFrame && previewUrl) {
          loadPreviewIntoFrame(previewUrl);
        }
      } else if (previewState.document && /^(ui:selection|ui:selection-clear|ui:selection-group|ui:layer-search|ui:zoom|ui:canvas-grid|data:update-selected-section|data:update-selected-element-content|data:update-selected-element-style|data:insert-section|data:reorder-sections|data:delete-section|data:duplicate-section|data:move-selection|data:paste-section|ui:copy-section|data:upsert-element|data:apply-asset|data:toggle-section-visibility|ui:toggle-section-lock|ui:device|history:undo|history:redo|history:jump)/.test(reason || "")) {
        syncPreviewWithState();
      }
    },
  };
}
