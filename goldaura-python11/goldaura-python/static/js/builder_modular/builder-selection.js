function getSelectedSection(state) {
  var selection = state.ui.selection || {};
  return (state.builderState.data.sections || []).find(function (section) {
    return section.id === selection.sectionId;
  }) || null;
}

function isLocked(state, sectionId) {
  return (state.ui.lockedSectionIds || []).indexOf(sectionId) >= 0;
}

export function createSelectionModule(core) {
  var dom = core.dom;
  var store = core.store;

function updateButtons(hasSelection, locked) {
  if (!dom.selectionToolbar) {
    return;
  }
  Array.prototype.forEach.call(dom.selectionToolbar.querySelectorAll("[data-builder-selection-action]"), function (button) {
    var action = button.getAttribute("data-builder-selection-action");
    var disabled = !hasSelection && action !== "drag";
    if (locked && ["move-up", "move-down", "delete", "drag"].indexOf(action) >= 0) {
      disabled = true;
    }
    button.disabled = disabled;
  });
}

  return {
    mount: function mount() {
      if (!dom.selectionToolbar) {
        return;
      }

      dom.selectionToolbar.addEventListener("click", function (event) {
        var button = event.target.closest("[data-builder-selection-action]");
        if (!button) {
          return;
        }
        var currentState = store.getState();
        var currentSelection = currentState.ui.selection || {};
        if (isLocked(currentState, currentSelection.sectionId) && ["move-up", "move-down", "delete"].indexOf(button.getAttribute("data-builder-selection-action")) >= 0) {
          store.actions.setFeedback("Unlock this section before moving or deleting it.");
          return;
        }
        var action = button.getAttribute("data-builder-selection-action");
        if (action === "move-up") {
          store.actions.moveSelection("up");
          store.actions.pushHistorySnapshot();
        } else if (action === "move-down") {
          store.actions.moveSelection("down");
          store.actions.pushHistorySnapshot();
        } else if (action === "duplicate") {
          store.actions.duplicateSelectedSection();
          store.actions.pushHistorySnapshot();
        } else if (action === "delete") {
          store.actions.deleteSelectedSection();
          store.actions.pushHistorySnapshot();
        } else if (action === "drag") {
          store.actions.setFeedback("Drag the selected section directly in the canvas preview.");
        }
      });

      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
          store.actions.clearSelection();
        }
      });
    },

    render: function render(state) {
      var selectedSection = getSelectedSection(state);
      var hasSelection = Boolean(selectedSection);
      var locked = hasSelection && isLocked(state, selectedSection.id);

      if (dom.selectionToolbar) {
        dom.selectionToolbar.hidden = !hasSelection;
        dom.selectionToolbar.classList.toggle("is-locked", locked);
      }
      updateButtons(hasSelection, locked);

      if (dom.selectedLabel) {
        dom.selectedLabel.textContent = hasSelection ? (selectedSection.title || selectedSection.type || "Section") : "Select a section";
      }

      if (dom.selectedComponent) {
        dom.selectedComponent.textContent = hasSelection
          ? (selectedSection.eyebrow || selectedSection.type || "Section")
          : "Choose a layer or drop a component to start editing.";
      }

      if (dom.selectionChip) {
        dom.selectionChip.textContent = hasSelection
          ? "Selected: " + (selectedSection.title || selectedSection.type || "Section")
          : "Select a section in the layers panel.";
      }

      if (dom.selectionStatus) {
        dom.selectionStatus.textContent = hasSelection
          ? (locked ? "Locked " : "Editing ") + (selectedSection.title || selectedSection.type || "section")
          : "No section selected";
      }

      if (dom.selectionStatusDisplay) {
        dom.selectionStatusDisplay.textContent = hasSelection
          ? (locked ? "Locked " : "Editing ") + (selectedSection.title || selectedSection.type || "section")
          : "No section selected";
      }

      if (dom.root) {
        dom.root.classList.toggle("has-builder-selection", hasSelection);
      }
    },
  };
}
