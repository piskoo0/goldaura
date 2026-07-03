function escapeAttribute(value) {
  return String(value || "").replace(/"/g, "&quot;");
}

function renderInput(label, field, value, type, binding) {
  var inputType = type || "text";
  var attributeName = binding === "element-style"
    ? "data-element-style-field"
    : binding === "element-content"
      ? "data-element-content-field"
      : "data-section-field";
  return [
    '<label class="builder-control">',
    "<span>" + label + "</span>",
    '<input type="' + inputType + '" value="' + escapeAttribute(value) + '" ' + attributeName + '="' + field + '">',
    "</label>",
  ].join("");
}

function renderTextarea(label, field, value, binding) {
  var attributeName = binding === "element-content" ? "data-element-content-field" : "data-section-field";
  return [
    '<label class="builder-control">',
    "<span>" + label + "</span>",
    '<textarea rows="4" ' + attributeName + '="' + field + '">' + String(value || "") + "</textarea>",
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

function emptyCard(message) {
  return '<div class="builder-empty-card"><h4>Nothing selected</h4><p>' + message + "</p></div>";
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

export function createInspectorModule(core) {
  var dom = core.dom;
  var store = core.store;

  function bindControlContainer(container) {
    if (!container || container.dataset.bound === "true") {
      return;
    }
    container.dataset.bound = "true";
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
        dom.contentControls.innerHTML = emptyCard("Select a section from the layers panel to edit its copy.");
        dom.styleControls.innerHTML = emptyCard("Color and element styling controls will appear here.");
        dom.spacingControls.innerHTML = emptyCard("Layout settings will appear here.");
        dom.visibilityControls.innerHTML = emptyCard("Responsive visibility controls will appear here.");
        dom.advancedControls.innerHTML = emptyCard("Advanced metadata will appear here.");
        return;
      }

      dom.contentControls.innerHTML = [
        renderGroup("Section Copy", "Narrative", [
          renderInput("Eyebrow", "eyebrow", section.eyebrow),
          renderInput("Title", "title", section.title),
          renderTextarea("Body", "body", section.body),
          renderInput("Button Label", "button_text", section.button_text),
          renderInput("Button URL", "button_url", section.button_url),
          renderTextarea("Items", "items", Array.isArray(section.items) ? section.items.join("\n") : ""),
        ]),
        activeElement ? renderGroup("Selected Element", "Inline binding", [
          renderInput("Text", "text", activeElement.content && activeElement.content.text, "text", "element-content"),
          renderInput("Link", "href", activeElement.content && activeElement.content.href, "url", "element-content"),
          renderInput("Image URL", "src", activeElement.content && activeElement.content.src, "text", "element-content"),
          renderInput("Alt Text", "alt", activeElement.content && activeElement.content.alt, "text", "element-content"),
        ]) : '<div class="builder-empty-card"><h4>No mapped element yet</h4><p>Double click text or media in the canvas to bind direct element editing.</p></div>',
      ].join("");

      dom.styleControls.innerHTML = [
        renderGroup("Section Tokens", "Brand surface", [
          renderInput("Background", "background_color", section.background_color, "color"),
          renderInput("Text", "text_color", section.text_color, "color"),
          renderInput("Accent", "accent_color", section.accent_color, "color"),
          renderInput("Image URL", "image_url", section.image_url),
        ]),
        activeElement ? renderGroup("Element Styling", currentDevice + " breakpoint", [
          renderInput("Text Color", "color", readStyleValue(activeElement, currentDevice, "color"), "color", "element-style"),
          renderInput("Background", "backgroundColor", readStyleValue(activeElement, currentDevice, "backgroundColor"), "color", "element-style"),
          renderInput("Font Size", "fontSize", readStyleValue(activeElement, currentDevice, "fontSize"), "text", "element-style"),
          renderSelect("Weight", "fontWeight", readStyleValue(activeElement, currentDevice, "fontWeight"), [
            { value: "", label: "Default" },
            { value: "400", label: "Regular" },
            { value: "500", label: "Medium" },
            { value: "600", label: "Semibold" },
            { value: "700", label: "Bold" },
            { value: "800", label: "Extra Bold" },
          ], "element-style"),
          renderInput("Radius", "borderRadius", readStyleValue(activeElement, currentDevice, "borderRadius"), "text", "element-style"),
          renderInput("Shadow", "boxShadow", readStyleValue(activeElement, currentDevice, "boxShadow"), "text", "element-style"),
          renderInput("Gradient", "backgroundImage", readStyleValue(activeElement, currentDevice, "backgroundImage"), "text", "element-style"),
        ]) : '<div class="builder-empty-card"><h4>Element style controls</h4><p>Select text, an image, or a button in the canvas to unlock element-level design controls.</p></div>',
      ].join("");

      dom.spacingControls.innerHTML = [
        renderGroup("Section Layout", "Structure", [
          renderSelect("Layout", "layout", section.layout, [
            { value: "editorial", label: "Editorial" },
            { value: "centered", label: "Centered" },
            { value: "split", label: "Split" },
            { value: "stack", label: "Stack" },
          ]),
        ]),
        activeElement ? renderGroup("Spacing", currentDevice + " breakpoint", [
          renderInput("Padding", "padding", readStyleValue(activeElement, currentDevice, "padding"), "text", "element-style"),
          renderInput("Margin", "margin", readStyleValue(activeElement, currentDevice, "margin"), "text", "element-style"),
          renderInput("Gap", "gap", readStyleValue(activeElement, currentDevice, "gap"), "text", "element-style"),
          renderInput("Width", "width", readStyleValue(activeElement, currentDevice, "width"), "text", "element-style"),
          renderInput("Min Height", "minHeight", readStyleValue(activeElement, currentDevice, "minHeight"), "text", "element-style"),
          renderSelect("Alignment", "textAlign", readStyleValue(activeElement, currentDevice, "textAlign"), [
            { value: "", label: "Default" },
            { value: "left", label: "Left" },
            { value: "center", label: "Center" },
            { value: "right", label: "Right" },
            { value: "justify", label: "Justify" },
          ], "element-style"),
        ]) : '<div class="builder-empty-card"><h4>Element spacing controls</h4><p>Select an element inside the canvas to tune spacing and alignment.</p></div>',
      ].join("");

      dom.visibilityControls.innerHTML = [
        renderGroup("Responsive Status", "Current breakpoint", [
          '<div class="builder-empty-card"><h4>' + currentDevice.charAt(0).toUpperCase() + currentDevice.slice(1) + '</h4><p>' + sectionVisibilityLabel(state, section) + '. Use the layer eye icon to toggle this section for the active device.</p></div>',
          activeElement ? '<div class="builder-inspector-meta">' + [
            renderPill("Selector", activeElement.selector),
            renderPill("Element", activeElement.type || "text"),
            renderPill("Breakpoint", currentDevice),
          ].join("") + "</div>" : "",
        ]),
      ].join("");

      dom.advancedControls.innerHTML = [
        renderGroup("Metadata", "System", [
          '<div class="builder-inspector-meta">' + [
            renderPill("Section ID", section.id),
            renderPill("Type", section.type),
            renderPill("Layout", section.layout || "editorial"),
            renderPill("Selection", activeElement ? activeElement.selector : "Section only"),
          ].join("") + "</div>",
          '<div class="builder-empty-card"><h4>Editing model</h4><p>Section fields sync the page schema. Element fields sync the existing selector-based style map used by preview rendering and save history.</p></div>',
        ]),
      ].join("");
    },
  };
}
