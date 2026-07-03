function escapeAttribute(value) {
  return String(value || "").replace(/"/g, "&quot;");
}

function renderInput(label, field, value, type, binding, placeholder) {
  var inputType = type || "text";
  var attributeName = binding === "element-style"
    ? "data-element-style-field"
    : binding === "element-content"
      ? "data-element-content-field"
      : "data-section-field";
  var placeholderMarkup = placeholder ? ' placeholder="' + escapeAttribute(placeholder) + '"' : "";
  return [
    '<label class="builder-control">',
    "<span>" + label + "</span>",
    '<input type="' + inputType + '" value="' + escapeAttribute(value) + '" ' + attributeName + '="' + field + '"' + placeholderMarkup + ">",
    "</label>",
  ].join("");
}

function renderTextarea(label, field, value, binding, placeholder) {
  var attributeName = binding === "element-content" ? "data-element-content-field" : "data-section-field";
  var placeholderMarkup = placeholder ? ' placeholder="' + escapeAttribute(placeholder) + '"' : "";
  return [
    '<label class="builder-control">',
    "<span>" + label + "</span>",
    '<textarea rows="4" ' + attributeName + '="' + field + '"' + placeholderMarkup + ">" + String(value || "") + "</textarea>",
    "</label>",
  ].join("");
}

function renderSelect(label, field, value, options, binding) {
  var attributeName = binding === "element-style" ? "data-element-style-field" : "data-section-field";
  return [
    '<label class="builder-control">',
    "<span>" + label + "</span>",
    '<select ' + attributeName + '="' + field + '">',
    options.map(function (option) {
      var selected = option.value === value ? " selected" : "";
      return '<option value="' + option.value + '"' + selected + ">" + option.label + "</option>";
    }).join(""),
    "</select>",
    "</label>",
  ].join("");
}

function renderControlRow(controls) {
  return '<div class="builder-control-row">' + controls.join("") + "</div>";
}

function renderGroup(title, hint, controls) {
  return [
    '<section class="builder-control-group">',
    '<header class="builder-control-group__head"><h4>' + title + "</h4><span>" + hint + "</span></header>",
    controls.join(""),
    "</section>",
  ].join("");
}

function renderPill(label, value) {
  return '<span class="builder-meta-pill"><strong>' + label + '</strong><span>' + value + "</span></span>";
}

function renderSpacingGrid(label, prefix, element, device) {
  var sides = [
    { key: "Top", token: "top" },
    { key: "Right", token: "right" },
    { key: "Bottom", token: "bottom" },
    { key: "Left", token: "left" },
  ];
  return [
    '<section class="builder-spacing-grid">',
    '<header class="builder-spacing-grid__head"><strong>' + label + "</strong><span>Individual sides</span></header>",
    '<div class="builder-spacing-grid__fields">',
    sides.map(function (side) {
      var field = prefix + side.key;
      return [
        '<label class="builder-spacing-grid__field">',
        "<span>" + side.token + "</span>",
        '<input type="text" data-element-style-field="' + field + '" value="' + escapeAttribute(readStyleValue(element, device, field)) + '" placeholder="0px">',
        "</label>",
      ].join("");
    }).join(""),
    "</div>",
    "</section>",
  ].join("");
}

function renderSegmentedButtons(field, currentValue, options) {
  return [
    '<div class="builder-segmented" data-builder-segmented="' + field + '">',
    options.map(function (option) {
      return [
        '<button type="button" class="builder-segmented__button',
        option.value === currentValue ? " is-active" : "",
        '" data-builder-style-preset="' + field + '" data-builder-style-value="' + option.value + '">',
        option.label,
        "</button>",
      ].join("");
    }).join(""),
    "</div>",
  ].join("");
}

function renderResponsiveCard(device, title, content) {
  return [
    '<article class="builder-responsive-card">',
    '<header class="builder-responsive-card__head"><strong>' + title + "</strong><span>" + device + "</span></header>",
    "<p>" + content + "</p>",
    "</article>",
  ].join("");
}

function renderSlider(label, field, value, min, max, step, suffix) {
  var numeric = parseFloat(String(value || "").replace(/[^\d.-]/g, ""));
  var resolved = Number.isFinite(numeric) ? numeric : min;
  return [
    '<label class="builder-slider-control">',
    '<span class="builder-slider-control__head"><strong>' + label + "</strong><em>" + resolved + (suffix || "") + "</em></span>",
    '<input type="range" min="' + min + '" max="' + max + '" step="' + step + '" value="' + resolved + '" data-builder-style-slider="' + field + '" data-builder-style-suffix="' + (suffix || "") + '">',
    "</label>",
  ].join("");
}

function renderCompositeSlider(label, composite, part, value, min, max, step, suffix) {
  var resolved = Number.isFinite(value) ? value : min;
  return [
    '<label class="builder-slider-control">',
    '<span class="builder-slider-control__head"><strong>' + label + "</strong><em>" + resolved + (suffix || "") + "</em></span>",
    '<input type="range" min="' + min + '" max="' + max + '" step="' + step + '" value="' + resolved + '" data-builder-style-composite="' + composite + '" data-builder-style-part="' + part + '" data-builder-style-suffix="' + (suffix || "") + '">',
    "</label>",
  ].join("");
}

function renderSwatchGrid(swatches, field, currentValue, binding) {
  var attributeName = binding === "section" ? "data-section-field" : "data-element-style-field";
  return [
    '<div class="builder-swatch-grid">',
    swatches.map(function (swatch) {
      return [
        '<button type="button" class="builder-swatch',
        swatch === currentValue ? " is-active" : "",
        '" style="--builder-swatch:' + escapeAttribute(swatch) + '" ' + attributeName + '="' + field + '" data-builder-preset-value="' + escapeAttribute(swatch) + '">',
        '<span class="builder-swatch__fill"></span>',
        "</button>",
      ].join("");
    }).join(""),
    "</div>",
  ].join("");
}

function renderTokenPreview(section) {
  var background = section.background_color || "#111111";
  var accent = section.accent_color || "#d4af37";
  var text = section.text_color || "#f5f1e8";
  return [
    '<div class="builder-token-preview" style="--builder-token-bg:' + escapeAttribute(background) + ";--builder-token-accent:" + escapeAttribute(accent) + ";--builder-token-text:" + escapeAttribute(text) + ';">',
    '<span class="builder-token-preview__eyebrow">Brand surface</span>',
    '<strong>' + (section.title || "Section title") + "</strong>",
    '<p>' + (section.body || "A premium layout preview for the current section tokens.") + "</p>",
    '<span class="builder-token-preview__cta">' + (section.button_text || "Call to action") + "</span>",
    "</div>",
  ].join("");
}

function parseTransformValue(value) {
  var input = String(value || "");
  var rotateMatch = input.match(/rotate\(([-\d.]+)deg\)/i);
  var scaleMatch = input.match(/scale\(([-\d.]+)\)/i);
  return {
    rotate: rotateMatch ? parseFloat(rotateMatch[1]) : 0,
    scale: scaleMatch ? parseFloat(scaleMatch[1]) : 1,
  };
}

function buildTransformValue(parts) {
  var tokens = [];
  if (parts.rotate) {
    tokens.push("rotate(" + parts.rotate + "deg)");
  }
  if (parts.scale && parts.scale !== 1) {
    tokens.push("scale(" + parts.scale + ")");
  }
  return tokens.join(" ");
}

function parseFilterValue(value) {
  var input = String(value || "");
  var blurMatch = input.match(/blur\(([-\d.]+)px\)/i);
  return {
    blur: blurMatch ? parseFloat(blurMatch[1]) : 0,
  };
}

function buildFilterValue(parts) {
  var tokens = [];
  if (parts.blur) {
    tokens.push("blur(" + parts.blur + "px)");
  }
  return tokens.join(" ");
}

function getSelectedSection(state) {
  return (state.builderState.data.sections || []).find(function (section) {
    return section.id === state.ui.selection.sectionId;
  }) || null;
}

function getActiveElement(state) {
  var index = state.ui.selection && typeof state.ui.selection.elementIndex === "number"
    ? state.ui.selection.elementIndex
    : -1;
  return index >= 0 && state.builderState.data.elements[index]
    ? state.builderState.data.elements[index]
    : null;
}

function emptyCard(message, title) {
  return '<div class="builder-empty-card"><h4>' + (title || "Nothing selected") + "</h4><p>" + message + "</p></div>";
}

function readStyleValue(element, device, key) {
  if (!element || !element.styles) {
    return "";
  }
  var deviceStyles = element.styles[device] || {};
  return deviceStyles[key] || "";
}

function sectionVisibilityLabel(state, section) {
  var activeElement = (state.builderState.data.elements || []).find(function (element) {
    return element.selector === '[data-cms-section-id="' + section.id + '"], [data-builder-section-id="' + section.id + '"]'
      || element.selector === '[data-cms-section-id="' + section.id + '"]'
      || element.selector === '[data-builder-section-id="' + section.id + '"]';
  });
  var deviceStyles = activeElement && activeElement.styles ? activeElement.styles[state.ui.currentDevice] || {} : {};
  return deviceStyles.display === "none" ? "Hidden on this device" : "Visible on this device";
}

function describeSelection(state, section, activeElement) {
  var groupIds = state.ui.selection && Array.isArray(state.ui.selection.groupIds) ? state.ui.selection.groupIds : [];
  if (groupIds.length > 1) {
    return {
      title: groupIds.length + " layers selected",
      subtitle: "Layout, ordering, and visibility remain available while multiple sections are selected.",
    };
  }
  if (activeElement) {
    return {
      title: activeElement.label || section.title || "Element selected",
      subtitle: "Editing a direct canvas target inside " + (section.title || section.type || "this section") + ".",
    };
  }
  return {
    title: section.title || section.type || "Section selected",
    subtitle: "Editing the mapped section schema used by save, publish, and version history.",
  };
}

export function createInspectorModule(core) {
  var dom = core.dom;
  var store = core.store;

  function bindControlContainer(container) {
    if (!container || container.dataset.bound === "true") {
      return;
    }
    container.dataset.bound = "true";

    container.addEventListener("click", function (event) {
      var presetButton = event.target.closest("[data-builder-style-preset]");
      if (!presetButton) {
        var valuePreset = event.target.closest("[data-builder-preset-value]");
        if (!valuePreset) {
          return;
        }
        var presetValue = valuePreset.getAttribute("data-builder-preset-value") || "";
        var sectionField = valuePreset.getAttribute("data-section-field");
        var elementStyleField = valuePreset.getAttribute("data-element-style-field");
        if (sectionField) {
          store.actions.updateSelectedSection(sectionField, presetValue);
          store.actions.pushHistorySnapshot();
        } else if (elementStyleField) {
          store.actions.updateSelectedElementStyle(elementStyleField, presetValue, store.getState().ui.currentDevice);
          store.actions.pushHistorySnapshot();
        }
        return;
      }
      var field = presetButton.getAttribute("data-builder-style-preset");
      var value = presetButton.getAttribute("data-builder-style-value") || "";
      if (!field) {
        return;
      }
      store.actions.updateSelectedElementStyle(field, value, store.getState().ui.currentDevice);
      store.actions.pushHistorySnapshot();
    });

    container.addEventListener("input", function (event) {
      var sectionField = event.target.getAttribute("data-section-field");
      if (sectionField) {
        var sectionValue = sectionField === "items"
          ? String(event.target.value || "").split(/\r?\n/).map(function (item) { return item.trim(); }).filter(Boolean)
          : event.target.value;
        store.actions.updateSelectedSection(sectionField, sectionValue);
        return;
      }

      var elementContentField = event.target.getAttribute("data-element-content-field");
      if (elementContentField) {
        store.actions.updateSelectedElementContent(elementContentField, event.target.value);
        return;
      }

      var elementStyleField = event.target.getAttribute("data-element-style-field");
      if (elementStyleField) {
        store.actions.updateSelectedElementStyle(elementStyleField, event.target.value, store.getState().ui.currentDevice);
        return;
      }

      var compositeField = event.target.getAttribute("data-builder-style-composite");
      if (compositeField) {
        var activeElement = getActiveElement(store.getState());
        if (!activeElement) {
          return;
        }
        var part = event.target.getAttribute("data-builder-style-part") || "";
        var nextValue = parseFloat(event.target.value || "0");
        if (compositeField === "transform") {
          var transformParts = parseTransformValue(readStyleValue(activeElement, store.getState().ui.currentDevice, "transform"));
          transformParts[part] = nextValue;
          store.actions.updateSelectedElementStyle("transform", buildTransformValue(transformParts), store.getState().ui.currentDevice);
          return;
        }
        if (compositeField === "filter") {
          var filterParts = parseFilterValue(readStyleValue(activeElement, store.getState().ui.currentDevice, "filter"));
          filterParts[part] = nextValue;
          store.actions.updateSelectedElementStyle("filter", buildFilterValue(filterParts), store.getState().ui.currentDevice);
          return;
        }
      }

      var sliderField = event.target.getAttribute("data-builder-style-slider");
      if (sliderField) {
        var sliderSuffix = event.target.getAttribute("data-builder-style-suffix") || "";
        store.actions.updateSelectedElementStyle(sliderField, String(event.target.value || "") + sliderSuffix, store.getState().ui.currentDevice);
      }
    });

    container.addEventListener("change", function () {
      store.actions.pushHistorySnapshot();
    });
  }

  function renderInspectorTabs(state) {
    dom.inspectorTabs.forEach(function (button) {
      var isActive = button.getAttribute("data-builder-inspector-tab") === state.ui.currentInspectorTab;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-selected", isActive ? "true" : "false");
    });

    dom.inspectorAccordions.forEach(function (item) {
      var key = item.getAttribute("data-builder-inspector-accordion");
      var isActive = key === state.ui.currentInspectorTab;
      item.classList.toggle("is-active", isActive);
      item.setAttribute("aria-expanded", isActive ? "true" : "false");
    });
  }

  return {
    mount: function mount() {
      dom.inspectorTabs.forEach(function (button) {
        button.addEventListener("click", function () {
          store.actions.setInspectorTab(button.getAttribute("data-builder-inspector-tab") || "content");
        });
      });

      bindControlContainer(dom.contentControls);
      bindControlContainer(dom.styleControls);
      bindControlContainer(dom.spacingControls);
      bindControlContainer(dom.visibilityControls);
      bindControlContainer(dom.advancedControls);
    },

    render: function render(state) {
      var section = getSelectedSection(state);
      var activeElement = getActiveElement(state);
      var currentDevice = state.ui.currentDevice || "desktop";
      renderInspectorTabs(state);

      if (dom.inspectorDevice) {
        dom.inspectorDevice.textContent = currentDevice.charAt(0).toUpperCase() + currentDevice.slice(1);
      }

      if (!section) {
        dom.contentControls.innerHTML = emptyCard("Select a section from the layers panel or click directly in the canvas to edit its copy.");
        dom.styleControls.innerHTML = emptyCard("Color, typography, and surface controls appear here once a layer is selected.");
        dom.spacingControls.innerHTML = emptyCard("Spacing, sizing, and alignment controls appear here once a layer is selected.");
        dom.visibilityControls.innerHTML = emptyCard("Responsive visibility and breakpoint hints appear here once a layer is selected.");
        dom.advancedControls.innerHTML = emptyCard("Metadata and selector details appear here once a layer is selected.");
        return;
      }

      var selectionMeta = describeSelection(state, section, activeElement);
      if (dom.selectedLabel) {
        dom.selectedLabel.textContent = selectionMeta.title;
      }
      if (dom.selectedComponent) {
        dom.selectedComponent.textContent = selectionMeta.subtitle;
      }

      dom.contentControls.innerHTML = [
        renderGroup("Section copy", "Story and structure", [
          renderControlRow([
            renderInput("Eyebrow", "eyebrow", section.eyebrow, "text", "section", "Luxury collection"),
            renderInput("Title", "title", section.title, "text", "section", "Section headline"),
          ]),
          renderTextarea("Body", "body", section.body, "section", "Describe the section narrative."),
          renderControlRow([
            renderInput("Button label", "button_text", section.button_text, "text", "section", "Shop now"),
            renderInput("Button URL", "button_url", section.button_url, "url", "section", "/collections"),
          ]),
          renderTextarea("Items", "items", Array.isArray(section.items) ? section.items.join("\n") : "", "section", "One item per line"),
        ]),
        activeElement && activeElement.type !== "section" ? renderGroup("Selected element", "Inline target", [
          renderControlRow([
            renderInput("Text", "text", activeElement.content && activeElement.content.text, "text", "element-content", "Visible copy"),
            renderInput("Link", "href", activeElement.content && activeElement.content.href, "url", "element-content", "https://"),
          ]),
          renderControlRow([
            renderInput("Image URL", "src", activeElement.content && activeElement.content.src, "text", "element-content", "https://"),
            renderInput("Alt text", "alt", activeElement.content && activeElement.content.alt, "text", "element-content", "Describe the image"),
          ]),
        ]) : emptyCard("Double click a heading, paragraph, button, or image in the canvas, or pick a nested target in Layers, to bind direct inline editing.", "No direct element selected"),
      ].join("");

      dom.styleControls.innerHTML = [
        renderGroup("Section tokens", "Brand surface", [
          renderTokenPreview(section),
          renderControlRow([
            renderInput("Background", "background_color", section.background_color, "color", "section"),
            renderInput("Text", "text_color", section.text_color, "color", "section"),
            renderInput("Accent", "accent_color", section.accent_color, "color", "section"),
          ]),
          renderSwatchGrid(["#111111", "#151515", "#1f1a17", "#d4af37", "#f4d774", "#3b82f6"], "accent_color", section.accent_color, "section"),
          renderInput("Image URL", "image_url", section.image_url, "text", "section", "Section background or media URL"),
        ]),
        activeElement ? renderGroup("Typography and surface", currentDevice + " breakpoint", [
          (function () {
            var transformParts = parseTransformValue(readStyleValue(activeElement, currentDevice, "transform"));
            var filterParts = parseFilterValue(readStyleValue(activeElement, currentDevice, "filter"));
            return [
              renderControlRow([
                renderCompositeSlider("Rotate", "transform", "rotate", transformParts.rotate, -180, 180, 1, "deg"),
                renderCompositeSlider("Scale", "transform", "scale", transformParts.scale, 0.5, 2, 0.05, "x"),
                renderCompositeSlider("Blur", "filter", "blur", filterParts.blur, 0, 40, 1, "px"),
              ]),
            ].join("");
          }()),
          renderSegmentedButtons("textTransform", readStyleValue(activeElement, currentDevice, "textTransform"), [
            { value: "", label: "Natural" },
            { value: "uppercase", label: "Upper" },
            { value: "capitalize", label: "Title" },
            { value: "lowercase", label: "Lower" },
          ]),
          renderControlRow([
            renderInput("Text color", "color", readStyleValue(activeElement, currentDevice, "color"), "color", "element-style"),
            renderInput("Background", "backgroundColor", readStyleValue(activeElement, currentDevice, "backgroundColor"), "color", "element-style"),
            renderInput("Gradient", "backgroundImage", readStyleValue(activeElement, currentDevice, "backgroundImage"), "text", "element-style", "linear-gradient(...)"),
          ]),
          renderSwatchGrid(["#f5f1e8", "#ffffff", "#d4af37", "#7dd3fc", "#111111", "#1f2937"], "color", readStyleValue(activeElement, currentDevice, "color"), "element-style"),
          renderControlRow([
            renderInput("Font size", "fontSize", readStyleValue(activeElement, currentDevice, "fontSize"), "text", "element-style", "18px"),
            renderInput("Line height", "lineHeight", readStyleValue(activeElement, currentDevice, "lineHeight"), "text", "element-style", "1.5"),
            renderInput("Letter spacing", "letterSpacing", readStyleValue(activeElement, currentDevice, "letterSpacing"), "text", "element-style", "0.02em"),
          ]),
          renderControlRow([
            renderSlider("Opacity", "opacity", readStyleValue(activeElement, currentDevice, "opacity") || "1", 0, 1, 0.05, ""),
            renderSlider("Radius", "borderRadius", readStyleValue(activeElement, currentDevice, "borderRadius") || "16px", 0, 64, 1, "px"),
            renderSlider("Border", "borderWidth", readStyleValue(activeElement, currentDevice, "borderWidth") || "0px", 0, 12, 1, "px"),
          ]),
          renderSelect("Weight", "fontWeight", readStyleValue(activeElement, currentDevice, "fontWeight"), [
            { value: "", label: "Default" },
            { value: "400", label: "Regular" },
            { value: "500", label: "Medium" },
            { value: "600", label: "Semibold" },
            { value: "700", label: "Bold" },
            { value: "800", label: "Extra Bold" },
          ], "element-style"),
          renderSegmentedButtons("textAlign", readStyleValue(activeElement, currentDevice, "textAlign"), [
            { value: "", label: "Auto" },
            { value: "left", label: "Left" },
            { value: "center", label: "Center" },
            { value: "right", label: "Right" },
          ]),
          renderSegmentedButtons("fontStyle", readStyleValue(activeElement, currentDevice, "fontStyle"), [
            { value: "", label: "Normal" },
            { value: "italic", label: "Italic" },
            { value: "oblique", label: "Oblique" },
            { value: "normal", label: "Reset" },
          ]),
          renderControlRow([
            renderInput("Radius", "borderRadius", readStyleValue(activeElement, currentDevice, "borderRadius"), "text", "element-style", "16px"),
            renderInput("Border", "borderWidth", readStyleValue(activeElement, currentDevice, "borderWidth"), "text", "element-style", "1px"),
            renderInput("Border color", "borderColor", readStyleValue(activeElement, currentDevice, "borderColor"), "color", "element-style"),
          ]),
          renderControlRow([
            renderInput("Shadow", "boxShadow", readStyleValue(activeElement, currentDevice, "boxShadow"), "text", "element-style", "0 20px 40px rgba(...)"),
            renderInput("Transition", "transition", readStyleValue(activeElement, currentDevice, "transition"), "text", "element-style", "all 180ms ease"),
            renderInput("Object fit", "objectFit", readStyleValue(activeElement, currentDevice, "objectFit"), "text", "element-style", "cover"),
          ]),
          renderSegmentedButtons("animation", readStyleValue(activeElement, currentDevice, "animation"), [
            { value: "", label: "None" },
            { value: "fadeIn 280ms ease both", label: "Fade" },
            { value: "riseIn 320ms ease both", label: "Rise" },
            { value: "pulseSoft 420ms ease both", label: "Pulse" },
          ]),
        ]) : emptyCard("Select a text, button, or image target in the canvas to unlock element-level typography and visual styling.", "Element styling locked"),
      ].join("");

      dom.spacingControls.innerHTML = [
        renderGroup("Section layout", "Composition", [
          renderControlRow([
            renderSelect("Layout", "layout", section.layout, [
              { value: "editorial", label: "Editorial" },
              { value: "centered", label: "Centered" },
              { value: "split", label: "Split" },
              { value: "stack", label: "Stack" },
            ], "section"),
          ]),
        ]),
        activeElement ? renderGroup("Element spacing", currentDevice + " breakpoint", [
          renderControlRow([
            renderInput("Padding", "padding", readStyleValue(activeElement, currentDevice, "padding"), "text", "element-style", "24px 32px"),
            renderInput("Margin", "margin", readStyleValue(activeElement, currentDevice, "margin"), "text", "element-style", "0 auto"),
            renderInput("Gap", "gap", readStyleValue(activeElement, currentDevice, "gap"), "text", "element-style", "16px"),
          ]),
          renderSpacingGrid("Padding", "padding", activeElement, currentDevice),
          renderSpacingGrid("Margin", "margin", activeElement, currentDevice),
          renderControlRow([
            renderInput("Width", "width", readStyleValue(activeElement, currentDevice, "width"), "text", "element-style", "100%"),
            renderInput("Max width", "maxWidth", readStyleValue(activeElement, currentDevice, "maxWidth"), "text", "element-style", "680px"),
            renderInput("Min height", "minHeight", readStyleValue(activeElement, currentDevice, "minHeight"), "text", "element-style", "420px"),
          ]),
          renderSegmentedButtons("justifyContent", readStyleValue(activeElement, currentDevice, "justifyContent"), [
            { value: "", label: "Auto" },
            { value: "flex-start", label: "Start" },
            { value: "center", label: "Center" },
            { value: "space-between", label: "Between" },
          ]),
          renderSegmentedButtons("alignItems", readStyleValue(activeElement, currentDevice, "alignItems"), [
            { value: "", label: "Auto" },
            { value: "flex-start", label: "Top" },
            { value: "center", label: "Middle" },
            { value: "flex-end", label: "Bottom" },
          ]),
          renderControlRow([
            renderInput("Grid columns", "gridTemplateColumns", readStyleValue(activeElement, currentDevice, "gridTemplateColumns"), "text", "element-style", "repeat(2, minmax(0, 1fr))"),
            renderInput("Align items", "alignItems", readStyleValue(activeElement, currentDevice, "alignItems"), "text", "element-style", "center"),
            renderInput("Overflow", "overflow", readStyleValue(activeElement, currentDevice, "overflow"), "text", "element-style", "hidden"),
          ]),
        ]) : emptyCard("Select an element inside the canvas to tune spacing, sizing, and alignment at the current breakpoint.", "Spacing controls locked"),
      ].join("");

      dom.visibilityControls.innerHTML = [
        renderGroup("Responsive status", "Current breakpoint", [
          '<div class="builder-inspector-meta">' + [
            renderPill("Current", currentDevice),
            renderPill("Visibility", sectionVisibilityLabel(state, section)),
            renderPill("Selection", activeElement ? (activeElement.type || "element") : "section"),
          ].join("") + "</div>",
          '<div class="builder-responsive-grid">' + [
            renderResponsiveCard("Desktop", "Desktop", "Use the toolbar to switch viewport scale while keeping the same backend page state."),
            renderResponsiveCard("Tablet", "Tablet", "Layer visibility is device-aware and syncs through the existing selector style map."),
            renderResponsiveCard("Mobile", "Mobile", "Element styles you adjust here persist per breakpoint without changing routes or APIs."),
          ].join("") + "</div>",
          emptyCard("Use the eye icon in Layers or the context menu in the canvas to hide a section on the active device only.", "Device-aware visibility"),
        ]),
      ].join("");

      dom.advancedControls.innerHTML = [
        renderGroup("Metadata", "System", [
          '<div class="builder-inspector-meta">' + [
            renderPill("Section ID", section.id),
            renderPill("Type", section.type),
            renderPill("Layout", section.layout || "editorial"),
            renderPill("Element selector", activeElement ? activeElement.selector : "Section schema"),
          ].join("") + "</div>",
          activeElement ? emptyCard("This selector maps directly into the existing frontend style registry used by live preview and persistence.", "Selector-bound editing") : emptyCard("Section fields write to the existing page schema, which keeps save, publish, preview, and version history fully compatible.", "Schema-bound editing"),
        ]),
      ].join("");
    },
  };
}
