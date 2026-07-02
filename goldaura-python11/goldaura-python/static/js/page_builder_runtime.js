(function () {
  var runtimeNode = document.getElementById("cms-page-runtime");
  if (!runtimeNode) {
    return;
  }

  var runtime;
  try {
    runtime = JSON.parse(runtimeNode.textContent || "null");
  } catch (error) {
    console.error("Failed to parse CMS runtime payload.", error);
    return;
  }

  if (!runtime || !runtime.data) {
    return;
  }

  var META_PREFIX = "__builder_meta__:";
  var REFERENCE_TYPE = "builder_reference";
  var HIDDEN_REFERENCE_TYPE = "builder_reference_hidden";
  var CUSTOM_HTML_TYPE = "custom_html";
  var state = { data: normalizeData(runtime.data) };

  ensureRuntimeStyles();

  window.__goldAuraPageBuilderRuntime = {
    render: render,
    collectSections: collectExistingSections,
    ensureSectionId: ensureSectionId
  };

  render(state.data);

  function render(nextData) {
    state.data = normalizeData(nextData || {});
    ensureRuntimeStyles();
    reconcileSections(state.data.sections);
    applyAllElements(state.data.elements);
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
    var normalized = {};
    Object.keys(raw || {}).forEach(function (key) {
      normalized[key] = String(raw[key] || "");
    });
    return normalized;
  }

  function normalizeSection(raw) {
    if (!raw || typeof raw !== "object") {
      return null;
    }

    return {
      id: String(raw.id || ""),
      type: String(raw.type || "section"),
      eyebrow: String(raw.eyebrow || ""),
      title: String(raw.title || ""),
      body: String(raw.body || ""),
      button_text: String(raw.button_text || ""),
      button_url: String(raw.button_url || ""),
      image_url: String(raw.image_url || ""),
      background_color: String(raw.background_color || ""),
      text_color: String(raw.text_color || ""),
      accent_color: String(raw.accent_color || ""),
      layout: String(raw.layout || ""),
      items: Array.isArray(raw.items) ? raw.items.map(function (item) { return String(item || ""); }) : []
    };
  }

  function reconcileSections(sections) {
    removeGeneratedSections();

    if (!Array.isArray(sections) || !sections.length) {
      return;
    }

    var existingLayers = collectExistingSections();
    var existingById = indexLayersById(existingLayers);

    sections.forEach(function (record) {
      if (!isHiddenReferenceRecord(record)) {
        return;
      }
      var hiddenNode = resolveExistingNode(record, existingById);
      if (hiddenNode && hiddenNode.parentNode) {
        hiddenNode.parentNode.removeChild(hiddenNode);
      }
    });

    existingLayers = collectExistingSections();
    existingById = indexLayersById(existingLayers);

    var managedExistingCount = existingLayers.filter(function (layer) {
      return sections.some(function (record) {
        return record.id === layer.sectionId && (isReferenceRecord(record) || isHiddenReferenceRecord(record));
      });
    }).length;
    var shouldManageOrder = sections.some(isReferenceRecord) && existingLayers.length > 0 && managedExistingCount >= existingLayers.length;

    if (!shouldManageOrder) {
      sections.forEach(function (record) {
        if (isReferenceRecord(record) || isHiddenReferenceRecord(record)) {
          return;
        }
        appendGeneratedRecord(record);
      });
      return;
    }

    var groupedNodes = {};
    sections.forEach(function (record) {
      if (isHiddenReferenceRecord(record)) {
        return;
      }

      var meta = parseSectionMeta(record);
      var node = isReferenceRecord(record) ? resolveExistingNode(record, existingById) : createNodeFromRecord(record);
      if (!node) {
        return;
      }

      var parentSignature = meta.parent || getParentSignature(node.parentElement) || "__default__";
      if (!groupedNodes[parentSignature]) {
        groupedNodes[parentSignature] = [];
      }
      groupedNodes[parentSignature].push(node);
    });

    Object.keys(groupedNodes).forEach(function (parentSignature) {
      var parent = findParentBySignature(parentSignature) || inferParentFromNodes(groupedNodes[parentSignature]) || getDefaultContainer();
      if (!parent) {
        return;
      }
      groupedNodes[parentSignature].forEach(function (node) {
        parent.appendChild(node);
      });
    });
  }

  function applyAllElements(elements) {
    elements.forEach(applyElement);
  }

  function applyElement(element) {
    if (!element || !element.selector) {
      return;
    }

    var node;
    try {
      node = document.querySelector(element.selector);
    } catch (error) {
      return;
    }

    if (!node) {
      return;
    }

    var content = element.content && typeof element.content === "object" ? element.content : {};
    var styles = element.styles && typeof element.styles === "object" ? element.styles : {};
    var device = getCurrentDevice();
    var styleMap = styles[device] || styles.desktop || {};

    if (element.type === "text" && typeof content.text === "string") {
      node.textContent = content.text;
    }

    if (element.type === "link") {
      if (typeof content.text === "string") {
        node.textContent = content.text;
      }
      if (node.hasAttribute("href") && typeof content.href === "string") {
        node.setAttribute("href", content.href);
      }
    }

    if (element.type === "image") {
      if (typeof content.src === "string" && content.src) {
        node.setAttribute("src", content.src);
      }
      if (typeof content.alt === "string") {
        node.setAttribute("alt", content.alt);
      }
    }

    Object.keys(styleMap).forEach(function (key) {
      node.style[key] = styleMap[key] || "";
    });
  }

  function appendGeneratedRecord(record) {
    var meta = parseSectionMeta(record);
    var parent = findParentBySignature(meta.parent) || getDefaultContainer();
    var node = createNodeFromRecord(record);
    if (!parent || !node) {
      return;
    }
    parent.appendChild(node);
  }

  function createNodeFromRecord(record) {
    if (!record) {
      return null;
    }

    if (record.type === CUSTOM_HTML_TYPE) {
      return createCustomHtmlNode(record);
    }

    return createStructuredNode(record);
  }

  function createCustomHtmlNode(record) {
    var meta = parseSectionMeta(record);
    var markup = String(meta.html || "").trim();
    var template = document.createElement("template");
    template.innerHTML = markup;

    var node = template.content.firstElementChild;
    if (!(node instanceof HTMLElement)) {
      node = document.createElement("section");
      node.innerHTML = markup || "";
    }

    sanitizeGeneratedNode(node);
    annotateGeneratedNode(node, record);
    return node;
  }

  function createStructuredNode(record) {
    var node = document.createElement("section");
    var variant = normalizeSlug(record.type || "section");
    node.className = "builder-generated-section builder-generated-section--" + variant;
    node.innerHTML = buildSectionMarkup(record);

    if (record.background_color) {
      node.style.background = record.background_color;
    }
    if (record.text_color) {
      node.style.color = record.text_color;
    }
    if (record.accent_color) {
      node.style.setProperty("--builder-runtime-accent", record.accent_color);
    }

    annotateGeneratedNode(node, record);
    return node;
  }

  function annotateGeneratedNode(node, record) {
    if (!node || !record) {
      return;
    }

    node.setAttribute("data-builder-generated", "true");
    node.setAttribute("data-cms-section-id", record.id || "");
    node.setAttribute("data-cms-section-type", record.type || "section");
    node.setAttribute("data-cms-section-title", record.title || "Section");
  }

  function sanitizeGeneratedNode(node) {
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
      scriptNode.parentNode.removeChild(scriptNode);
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

  function buildSectionMarkup(record) {
    var sectionType = normalizeSlug(record.type || "section");
    var title = escapeHtml(record.title || "Luxury Section");
    var eyebrow = escapeHtml(record.eyebrow || deriveSectionLabel(sectionType));
    var body = escapeHtml(record.body || "Curate premium storytelling directly inside the GOLD Aura builder.");
    var buttonText = escapeHtml(record.button_text || "Explore");
    var buttonUrl = escapeAttribute(record.button_url || "#");
    var imageUrl = escapeAttribute(record.image_url || "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?auto=format&fit=crop&w=1200&q=80");
    var items = getVisibleItems(record);

    if (sectionType === "announcement-bar" || sectionType === "announcement_bar" || sectionType === "banner") {
      return [
        '<div class="builder-generated-announcement">',
        '<span class="builder-generated-announcement__label">' + eyebrow + "</span>",
        '<div class="builder-generated-announcement__track">',
        (items.length ? items : [record.title || "Luxury message", record.body || "Premium delivery", "Editorial storytelling"]).map(function (item) {
          return '<span>' + escapeHtml(item) + "</span>";
        }).join(""),
        "</div>",
        "</div>"
      ].join("");
    }

    if (sectionType === "navbar") {
      return [
        '<div class="builder-generated-nav">',
        '<div class="builder-generated-nav__brand">',
        '<span class="builder-generated-nav__mark">GA</span>',
        "<strong>" + title + "</strong>",
        "</div>",
        '<nav class="builder-generated-nav__links">',
        (items.length ? items : ["Home", "Shop", "About", "Contact"]).map(function (item) {
          return '<a href="#">' + escapeHtml(item) + "</a>";
        }).join(""),
        "</nav>",
        '<a href="' + buttonUrl + '" class="builder-generated-nav__action">' + buttonText + "</a>",
        "</div>"
      ].join("");
    }

    if (sectionType === "heading") {
      return [
        '<div class="builder-generated-section__copy builder-generated-section__copy--single">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        "</div>"
      ].join("");
    }

    if (sectionType === "text") {
      return [
        '<article class="builder-generated-copy-block">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</article>"
      ].join("");
    }

    if (sectionType === "button") {
      return [
        '<div class="builder-generated-button-block">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<a href="' + buttonUrl + '" class="builder-generated-section__cta" data-cms-editable="cta">' + buttonText + "</a>",
        "</div>"
      ].join("");
    }

    if (sectionType === "divider") {
      return '<div class="builder-generated-section__divider" aria-hidden="true"></div>';
    }

    if (sectionType === "spacer") {
      return '<div class="builder-generated-section__spacer" aria-hidden="true"></div>';
    }

    if (sectionType === "image") {
      return [
        '<div class="builder-generated-section__media builder-generated-section__media--feature">',
        '<img src="' + imageUrl + '" alt="' + title + '" data-cms-editable="media">',
        "</div>",
        '<div class="builder-generated-section__copy">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>"
      ].join("");
    }

    if (sectionType === "gallery") {
      return [
        '<div class="builder-generated-section__copy builder-generated-section__copy--single">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>",
        '<div class="builder-generated-gallery">',
        [imageUrl].concat(items.slice(0, 2).map(function () { return imageUrl; })).slice(0, 3).map(function (src) {
          return '<div class="builder-generated-gallery__item"><img src="' + src + '" alt="' + title + '"></div>';
        }).join(""),
        "</div>"
      ].join("");
    }

    if (sectionType === "video") {
      return [
        '<div class="builder-generated-video">',
        '<div class="builder-generated-video__poster"><img src="' + imageUrl + '" alt="' + title + '"></div>',
        '<button type="button" class="builder-generated-video__play" aria-label="Play video"><i class="bi bi-play-fill"></i></button>',
        "</div>",
        '<div class="builder-generated-section__copy">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>"
      ].join("");
    }

    if (sectionType === "map") {
      return [
        '<div class="builder-generated-map">',
        '<div class="builder-generated-map__pin"><i class="bi bi-geo-alt-fill"></i></div>',
        '<strong>' + title + "</strong>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>"
      ].join("");
    }

    if (sectionType === "product-grid" || sectionType === "product_grid" || sectionType === "featured-products" || sectionType === "featured_products" || sectionType === "collection" || sectionType === "collection-carousel" || sectionType === "collection_carousel") {
      return [
        '<div class="builder-generated-section__copy builder-generated-section__copy--single">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>",
        '<div class="builder-generated-commerce-grid">',
        (items.length ? items : ["Signature Tote", "Aurora Clutch", "Noir Edit"]).slice(0, 3).map(function (item) {
          return [
            '<article class="builder-generated-commerce-card">',
            '<div class="builder-generated-commerce-card__thumb"><img src="' + imageUrl + '" alt="' + escapeAttribute(item) + '"></div>',
            '<strong>' + escapeHtml(item) + "</strong>",
            '<span>Premium collection feature</span>',
            "</article>"
          ].join("");
        }).join(""),
        "</div>"
      ].join("");
    }

    if (sectionType === "newsletter") {
      return [
        '<div class="builder-generated-section__copy">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>",
        '<form class="builder-generated-form" action="#" method="post">',
        '<input type="email" placeholder="Your email address" aria-label="Email address">',
        '<button type="submit" data-cms-editable="cta">' + buttonText + "</button>",
        "</form>"
      ].join("");
    }

    if (sectionType === "testimonials" || sectionType === "testimonial-stack" || sectionType === "testimonial_stack") {
      return [
        '<div class="builder-generated-section__copy builder-generated-section__copy--single">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        "</div>",
        '<div class="builder-generated-quote-grid">',
        (items.length ? items : ["Elegant details and premium finish.", "A luxury storefront experience.", "Beautiful craftsmanship throughout."]).slice(0, 3).map(function (item) {
          return '<article><p>"' + escapeHtml(item) + '"</p><strong>GOLD Aura Client</strong></article>';
        }).join(""),
        "</div>"
      ].join("");
    }

    if (sectionType === "faq") {
      return [
        '<div class="builder-generated-section__copy builder-generated-section__copy--single">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        "</div>",
        '<div class="builder-generated-faq">',
        (items.length ? items : ["Delivery & returns", "Concierge support", "Signature packaging"]).slice(0, 3).map(function (item, index) {
          return [
            "<article>",
            "<strong>" + escapeHtml(item) + "</strong>",
            '<p data-cms-editable="body">' + (index === 0 ? body : "Refine this answer from the Website Builder properties panel.") + "</p>",
            "</article>"
          ].join("");
        }).join(""),
        "</div>"
      ].join("");
    }

    if (sectionType === "contact" || sectionType === "contact-section" || sectionType === "contact_section") {
      return [
        '<div class="builder-generated-section__copy">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        '<a href="' + buttonUrl + '" class="builder-generated-section__cta" data-cms-editable="cta">' + buttonText + "</a>",
        "</div>",
        '<div class="builder-generated-contact-grid">',
        (items.length ? items : ["Email concierge", "WhatsApp assistance", "Private showroom"]).slice(0, 3).map(function (item) {
          return "<article><strong>" + escapeHtml(item) + "</strong><span>Premium support channel</span></article>";
        }).join(""),
        "</div>"
      ].join("");
    }

    if (sectionType === "countdown") {
      return [
        '<div class="builder-generated-section__copy">',
        '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
        '<h2 data-cms-editable="headline">' + title + "</h2>",
        '<p data-cms-editable="body">' + body + "</p>",
        '<div class="builder-generated-section__countdown"><span>08</span><span>18</span><span>42</span><span>12</span></div>',
        "</div>"
      ].join("");
    }

    if (sectionType === "footer") {
      return [
        '<div class="builder-generated-footer">',
        '<div class="builder-generated-footer__brand">',
        '<span class="builder-generated-nav__mark">GA</span>',
        "<strong>" + title + "</strong>",
        "<p>" + body + "</p>",
        "</div>",
        '<div class="builder-generated-footer__columns">',
        (items.length ? items : ["Navigation", "Concierge", "Social"]).slice(0, 3).map(function (item) {
          return "<article><strong>" + escapeHtml(item) + "</strong><span>Luxury link group</span></article>";
        }).join(""),
        "</div>",
        "</div>"
      ].join("");
    }

    return [
      '<div class="builder-generated-section__copy">',
      '<span class="builder-generated-section__eyebrow">' + eyebrow + "</span>",
      '<h2 data-cms-editable="headline">' + title + "</h2>",
      '<p data-cms-editable="body">' + body + "</p>",
      '<a href="' + buttonUrl + '" class="builder-generated-section__cta" data-cms-editable="cta">' + buttonText + "</a>",
      "</div>",
      '<div class="builder-generated-section__media"><img src="' + imageUrl + '" alt="' + title + '" data-cms-editable="media"></div>'
    ].join("");
  }

  function collectExistingSections() {
    var selectors = [
      "[data-cms-section-id]",
      "main > section",
      "main > header",
      "main .page-hero",
      "main .contact-layout",
      "main .about-hero",
      "main .ga-editorial",
      "main .ga-usps",
      "main .ga-newsletter",
      "footer"
    ];
    var layers = [];
    var seen = {};

    selectors.forEach(function (selector) {
      Array.prototype.forEach.call(document.querySelectorAll(selector), function (node) {
        if (!(node instanceof HTMLElement)) {
          return;
        }
        if (node.getAttribute("data-builder-generated") === "true") {
          return;
        }
        if (node.offsetParent === null && getComputedStyleSafe(node).position !== "fixed") {
          return;
        }

        var sectionId = ensureSectionId(node);
        if (!sectionId || seen[sectionId]) {
          return;
        }

        seen[sectionId] = true;
        layers.push({
          sectionId: sectionId,
          node: node
        });
      });
    });

    return layers;
  }

  function ensureSectionId(node) {
    if (!node) {
      return "";
    }

    if (node.dataset.cmsSectionId) {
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
        var parent = node.parentNode && node.parentNode.children ? node.parentNode.children : [node];
        node.dataset.builderSectionId = node.tagName.toLowerCase() + "-" + Array.prototype.indexOf.call(parent, node);
      }
    }

    return String(node.dataset.builderSectionId || "");
  }

  function indexLayersById(layers) {
    var indexed = {};
    layers.forEach(function (layer) {
      indexed[layer.sectionId] = layer.node;
    });
    return indexed;
  }

  function resolveExistingNode(record, existingById) {
    if (!record) {
      return null;
    }

    if (record.id && existingById[record.id]) {
      return existingById[record.id];
    }

    var meta = parseSectionMeta(record);
    if (meta.selector) {
      try {
        var selectorMatch = document.querySelector(meta.selector);
        if (selectorMatch instanceof HTMLElement) {
          return selectorMatch;
        }
      } catch (error) {
        return null;
      }
    }

    if (record.id) {
      return document.querySelector('[data-cms-section-id="' + escapeSelectorValue(record.id) + '"], [data-builder-section-id="' + escapeSelectorValue(record.id) + '"]');
    }

    return null;
  }

  function parseSectionMeta(record) {
    var meta = {};
    (Array.isArray(record && record.items) ? record.items : []).forEach(function (item) {
      if (typeof item !== "string" || item.indexOf(META_PREFIX) !== 0) {
        return;
      }
      try {
        Object.assign(meta, JSON.parse(item.slice(META_PREFIX.length)));
      } catch (error) {
        return;
      }
    });
    return meta;
  }

  function getVisibleItems(record) {
    return (Array.isArray(record && record.items) ? record.items : []).filter(function (item) {
      return typeof item === "string" && item.indexOf(META_PREFIX) !== 0 && item.trim();
    });
  }

  function isReferenceRecord(record) {
    return record && record.type === REFERENCE_TYPE;
  }

  function isHiddenReferenceRecord(record) {
    return record && record.type === HIDDEN_REFERENCE_TYPE;
  }

  function findParentBySignature(signature) {
    if (!signature || signature === "__default__") {
      return getDefaultContainer();
    }

    if (signature === "body") {
      return document.body;
    }

    try {
      var match = document.querySelector(signature);
      return match instanceof HTMLElement ? match : null;
    } catch (error) {
      return null;
    }
  }

  function inferParentFromNodes(nodes) {
    for (var index = 0; index < nodes.length; index += 1) {
      if (nodes[index] && nodes[index].parentElement) {
        return nodes[index].parentElement;
      }
    }
    return null;
  }

  function getParentSignature(node) {
    if (!node) {
      return "";
    }
    if (node === document.body) {
      return "body";
    }
    return deriveNodeSignature(node);
  }

  function deriveNodeSignature(node) {
    if (!node) {
      return "";
    }
    if (node.id) {
      return "#" + node.id;
    }
    if (node.tagName && node.tagName.toLowerCase() === "main") {
      return "main";
    }
    if (node.tagName && node.tagName.toLowerCase() === "footer") {
      return "footer";
    }
    if (node.dataset && node.dataset.cmsSectionId) {
      return '[data-cms-section-id="' + node.dataset.cmsSectionId + '"]';
    }
    if (node.className && typeof node.className === "string") {
      var firstClass = node.className.split(/\s+/).filter(Boolean)[0];
      if (firstClass) {
        return "." + firstClass;
      }
    }
    return node.tagName ? node.tagName.toLowerCase() : "";
  }

  function getDefaultContainer() {
    return document.querySelector("main") || document.querySelector(".site-main") || document.body;
  }

  function removeGeneratedSections() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-builder-generated="true"]'), function (node) {
      if (node.parentNode) {
        node.parentNode.removeChild(node);
      }
    });
  }

  function ensureRuntimeStyles() {
    if (document.getElementById("builder-runtime-styles")) {
      return;
    }

    var style = document.createElement("style");
    style.id = "builder-runtime-styles";
    style.textContent = [
      '.builder-generated-section { --builder-runtime-accent: #D4AF37; display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(240px, 0.9fr); gap: clamp(1.25rem, 2vw, 2.5rem); align-items: center; padding: clamp(1.6rem, 3vw, 3rem); margin: 0; background: radial-gradient(circle at top left, rgba(212, 175, 55, 0.18), transparent 28%), linear-gradient(135deg, #141414 0%, #0f0f0f 100%); color: #FFFFFF; border-top: 1px solid rgba(212, 175, 55, 0.10); border-bottom: 1px solid rgba(212, 175, 55, 0.12); }',
      '.builder-generated-section--divider, .builder-generated-section--spacer { grid-template-columns: 1fr; }',
      '.builder-generated-section__copy { display: grid; gap: 0.9rem; }',
      '.builder-generated-section__copy--single { grid-column: 1 / -1; max-width: 900px; }',
      '.builder-generated-section__eyebrow { display: inline-flex; width: fit-content; min-height: 1.7rem; padding: 0 0.7rem; border-radius: 999px; background: rgba(212, 175, 55, 0.12); border: 1px solid rgba(212, 175, 55, 0.18); color: #D4AF37; font-size: 0.72rem; font-weight: 900; letter-spacing: 0.12em; text-transform: uppercase; }',
      '.builder-generated-section h1, .builder-generated-section h2, .builder-generated-section h3 { margin: 0; color: #FFFFFF; font-family: "Playfair Display", serif; font-size: clamp(2rem, 3.6vw, 3.6rem); line-height: 1.05; }',
      '.builder-generated-section p { margin: 0; color: rgba(255, 255, 255, 0.72); font-size: 1rem; line-height: 1.65; }',
      '.builder-generated-section__cta, .builder-generated-nav__action, .builder-generated-form button { display: inline-flex; align-items: center; justify-content: center; width: fit-content; min-height: 3rem; padding: 0 1.2rem; border-radius: 999px; background: linear-gradient(145deg, #F2D977, #D4AF37); color: #111111; text-decoration: none; font-weight: 800; border: 0; box-shadow: 0 16px 32px rgba(212, 175, 55, 0.18); transition: transform 200ms ease, box-shadow 200ms ease, filter 200ms ease; }',
      '.builder-generated-section__cta:hover, .builder-generated-nav__action:hover, .builder-generated-form button:hover { transform: translateY(-1px); box-shadow: 0 20px 40px rgba(212, 175, 55, 0.22); filter: brightness(1.03); }',
      '.builder-generated-section__media, .builder-generated-video, .builder-generated-map { position: relative; min-height: 240px; border-radius: 24px; overflow: hidden; background: rgba(255, 255, 255, 0.05); box-shadow: 0 24px 48px rgba(0, 0, 0, 0.24); }',
      '.builder-generated-section__media img, .builder-generated-video__poster img, .builder-generated-gallery__item img, .builder-generated-commerce-card__thumb img { width: 100%; height: 100%; object-fit: cover; }',
      '.builder-generated-gallery, .builder-generated-commerce-grid, .builder-generated-quote-grid, .builder-generated-contact-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; grid-column: 1 / -1; }',
      '.builder-generated-gallery__item, .builder-generated-commerce-card, .builder-generated-quote-grid article, .builder-generated-contact-grid article, .builder-generated-faq article { border-radius: 20px; overflow: hidden; background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(212, 175, 55, 0.10); box-shadow: 0 18px 36px rgba(0, 0, 0, 0.18); }',
      '.builder-generated-gallery__item { min-height: 220px; }',
      '.builder-generated-commerce-card { padding: 0.9rem; display: grid; gap: 0.75rem; }',
      '.builder-generated-commerce-card__thumb { min-height: 220px; border-radius: 18px; overflow: hidden; }',
      '.builder-generated-commerce-card strong, .builder-generated-quote-grid strong, .builder-generated-contact-grid strong, .builder-generated-footer strong { color: #FFFFFF; }',
      '.builder-generated-commerce-card span, .builder-generated-contact-grid span, .builder-generated-footer span { color: rgba(255, 255, 255, 0.62); }',
      '.builder-generated-button-block, .builder-generated-copy-block { display: grid; gap: 0.9rem; }',
      '.builder-generated-section__divider { width: 100%; height: 1px; background: linear-gradient(90deg, transparent, rgba(212, 175, 55, 0.34), transparent); }',
      '.builder-generated-section__spacer { width: 100%; min-height: 4rem; border-radius: 22px; border: 1px dashed rgba(212, 175, 55, 0.18); background: rgba(255, 255, 255, 0.02); }',
      '.builder-generated-announcement { display: flex; align-items: center; gap: 1rem; grid-column: 1 / -1; width: 100%; min-height: 3.1rem; padding: 0.75rem 1rem; border-radius: 999px; border: 1px solid rgba(212, 175, 55, 0.18); background: rgba(255, 255, 255, 0.04); overflow: hidden; }',
      '.builder-generated-announcement__label { color: #D4AF37; font-size: 0.72rem; font-weight: 900; letter-spacing: 0.12em; text-transform: uppercase; white-space: nowrap; }',
      '.builder-generated-announcement__track { display: flex; flex-wrap: wrap; gap: 1rem; color: rgba(255, 255, 255, 0.76); }',
      '.builder-generated-nav { display: flex; align-items: center; justify-content: space-between; gap: 1rem; grid-column: 1 / -1; width: 100%; padding: 1rem 1.2rem; border-radius: 24px; border: 1px solid rgba(212, 175, 55, 0.16); background: rgba(17, 17, 17, 0.86); backdrop-filter: blur(18px); }',
      '.builder-generated-nav__brand { display: inline-flex; align-items: center; gap: 0.8rem; color: #FFFFFF; }',
      '.builder-generated-nav__mark { display: inline-grid; place-items: center; width: 2.6rem; height: 2.6rem; border-radius: 16px; background: linear-gradient(145deg, #F2D977, #D4AF37); color: #111111; font-weight: 900; }',
      '.builder-generated-nav__links { display: inline-flex; flex-wrap: wrap; gap: 0.8rem; }',
      '.builder-generated-nav__links a { color: rgba(255, 255, 255, 0.74); text-decoration: none; font-weight: 700; transition: color 200ms ease; }',
      '.builder-generated-nav__links a:hover { color: #FFFFFF; }',
      '.builder-generated-video__play { position: absolute; inset: 50% auto auto 50%; width: 4rem; height: 4rem; margin: -2rem 0 0 -2rem; border: 0; border-radius: 999px; background: rgba(17, 17, 17, 0.82); color: #FFFFFF; font-size: 1.5rem; box-shadow: 0 18px 36px rgba(0, 0, 0, 0.24); }',
      '.builder-generated-map { display: grid; place-items: center; gap: 0.6rem; padding: 1.2rem; text-align: center; }',
      '.builder-generated-map__pin { display: inline-grid; place-items: center; width: 3.6rem; height: 3.6rem; border-radius: 18px; background: rgba(212, 175, 55, 0.14); color: #D4AF37; font-size: 1.2rem; }',
      '.builder-generated-form { display: grid; gap: 0.8rem; min-width: min(440px, 100%); }',
      '.builder-generated-form input { min-height: 3rem; border-radius: 999px; border: 1px solid rgba(212, 175, 55, 0.18); background: rgba(17, 17, 17, 0.82); color: #FFFFFF; padding: 0 1rem; }',
      '.builder-generated-form input::placeholder { color: rgba(255, 255, 255, 0.44); }',
      '.builder-generated-quote-grid article, .builder-generated-contact-grid article, .builder-generated-faq article { padding: 1rem 1.1rem; }',
      '.builder-generated-quote-grid p { font-size: 0.96rem; }',
      '.builder-generated-faq { display: grid; gap: 0.85rem; grid-column: 1 / -1; }',
      '.builder-generated-faq strong { display: block; margin-bottom: 0.45rem; color: #FFFFFF; }',
      '.builder-generated-section__countdown { display: flex; flex-wrap: wrap; gap: 0.7rem; }',
      '.builder-generated-section__countdown span { display: inline-flex; align-items: center; justify-content: center; min-width: 3.5rem; min-height: 3.5rem; border-radius: 18px; background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(212, 175, 55, 0.14); color: #FFFFFF; font-size: 1.1rem; font-weight: 900; }',
      '.builder-generated-footer { display: grid; gap: 1.2rem; grid-column: 1 / -1; }',
      '.builder-generated-footer__brand { display: grid; gap: 0.7rem; max-width: 520px; }',
      '.builder-generated-footer__columns { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }',
      '.builder-generated-footer__columns article { padding: 1rem 1.1rem; border-radius: 20px; background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(212, 175, 55, 0.10); }',
      '@media (max-width: 900px) { .builder-generated-section { grid-template-columns: 1fr; } .builder-generated-gallery, .builder-generated-commerce-grid, .builder-generated-quote-grid, .builder-generated-contact-grid, .builder-generated-footer__columns { grid-template-columns: 1fr; } .builder-generated-nav { flex-direction: column; align-items: flex-start; } }'
    ].join("");
    document.head.appendChild(style);
  }

  function getCurrentDevice() {
    var width = window.innerWidth || document.documentElement.clientWidth || 1440;
    if (width <= 767) {
      return "mobile";
    }
    if (width <= 1100) {
      return "tablet";
    }
    return "desktop";
  }

  function getComputedStyleSafe(node) {
    try {
      return window.getComputedStyle(node);
    } catch (error) {
      return { position: "" };
    }
  }

  function deriveSectionLabel(value) {
    var normalized = String(value || "").replace(/[_-]+/g, " ").trim();
    if (!normalized) {
      return "Luxury section";
    }
    return normalized;
  }

  function normalizeSlug(value) {
    return String(value || "")
      .trim()
      .toLowerCase()
      .replace(/\s+/g, "-")
      .replace(/[^a-z0-9_-]/g, "");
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

  function escapeSelectorValue(value) {
    return String(value == null ? "" : value).replace(/"/g, '\\"');
  }
})();
