function getSelectedSection(state) {
  var selection = state.ui.selection || {};
  return (state.builderState.data.sections || []).find(function (section) {
    return section.id === selection.sectionId;
  }) || null;
}

function getSelectedElement(state) {
  var index = state.ui.selection && typeof state.ui.selection.elementIndex === "number"
    ? state.ui.selection.elementIndex
    : -1;
  return index >= 0 && (state.builderState.data.elements || [])[index]
    ? state.builderState.data.elements[index]
    : null;
}

function isLocked(state, sectionId) {
  return (state.ui.lockedSectionIds || []).indexOf(sectionId) >= 0;
}

function isTypingTarget(target) {
  return target && (target.closest("input, textarea, select") || target.isContentEditable);
}

function updateButtons(dom, hasSelection, locked) {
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

function hideContextMenu(dom) {
  if (dom.contextMenu) {
    dom.contextMenu.hidden = true;
  }
}

export function createSelectionModule(core) {
  var dom = core.dom;
  var store = core.store;

  function handleContextAction(action) {
    var state = store.getState();
    var selectedSection = getSelectedSection(state);
    if (!selectedSection) {
      return;
    }
    if (action === "duplicate") {
      store.actions.duplicateSelectedSection();
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Section duplicated.");
    } else if (action === "delete") {
      if (isLocked(state, selectedSection.id)) {
        store.actions.setFeedback("Unlock this section before deleting it.");
      } else {
        store.actions.deleteSelectedSection();
        store.actions.pushHistorySnapshot();
        store.actions.setFeedback("Section deleted.");
      }
    } else if (action === "copy") {
      store.actions.copySelectedSection();
      store.actions.setFeedback("Section copied.");
    } else if (action === "paste") {
      store.actions.pasteCopiedSection();
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Copied section pasted.");
    } else if (action === "hide") {
      store.actions.toggleSectionVisibility(selectedSection.id);
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Section visibility updated for this device.");
    } else if (action === "lock") {
      store.actions.toggleSectionLock(selectedSection.id);
      store.actions.setFeedback(isLocked(state, selectedSection.id) ? "Section unlocked." : "Section locked.");
    } else if (action === "backward") {
      if (!isLocked(state, selectedSection.id)) {
        store.actions.moveSelection("up");
        store.actions.pushHistorySnapshot();
        store.actions.setFeedback("Section moved backward.");
      }
    } else if (action === "forward") {
      if (!isLocked(state, selectedSection.id)) {
        store.actions.moveSelection("down");
        store.actions.pushHistorySnapshot();
        store.actions.setFeedback("Section moved forward.");
      }
    }
    hideContextMenu(dom);
  }

  return {
    mount: function mount() {
      if (dom.selectionToolbar) {
        dom.selectionToolbar.addEventListener("click", function (event) {
          var button = event.target.closest("[data-builder-selection-action]");
          if (!button) {
            return;
          }
          var currentState = store.getState();
          var currentSelection = currentState.ui.selection || {};
          var action = button.getAttribute("data-builder-selection-action");
          if (isLocked(currentState, currentSelection.sectionId) && ["move-up", "move-down", "delete"].indexOf(action) >= 0) {
            store.actions.setFeedback("Unlock this section before moving or deleting it.");
            return;
          }

          if (action === "move-up") {
            store.actions.moveSelection("up");
            store.actions.pushHistorySnapshot();
          } else if (action === "move-down") {
            store.actions.moveSelection("down");
            store.actions.pushHistorySnapshot();
          } else if (action === "save-reusable") {
            var selectedSection = getSelectedSection(currentState);
            if (!selectedSection) {
              store.actions.setFeedback("Select a section before saving it as reusable.");
              return;
            }
            var name = window.prompt("Reusable component name", selectedSection.title || selectedSection.eyebrow || "Reusable section");
            if (!name) {
              return;
            }
            store.actions.saveSelectionAsReusable(name);
            store.actions.setComponentCategory("reusable");
            store.actions.setFeedback("Reusable component saved.");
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
      }

      if (dom.contextMenu) {
        dom.contextMenu.addEventListener("click", function (event) {
          var button = event.target.closest("[data-builder-context-action]");
          if (!button) {
            return;
          }
          handleContextAction(button.getAttribute("data-builder-context-action") || "");
        });
      }

      document.addEventListener("click", function (event) {
        if (dom.contextMenu && !event.target.closest("[data-builder-context-menu]")) {
          hideContextMenu(dom);
        }
      });

      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
          hideContextMenu(dom);
          store.actions.clearSelection();
          return;
        }
        if ((event.key === "Delete" || event.key === "Backspace") && !isTypingTarget(event.target)) {
          var currentState = store.getState();
          var selectedSection = getSelectedSection(currentState);
          if (selectedSection && !isLocked(currentState, selectedSection.id)) {
            event.preventDefault();
            store.actions.deleteSelectedSection();
            store.actions.pushHistorySnapshot();
            store.actions.setFeedback("Section deleted.");
          }
          return;
        }
        if (isTypingTarget(event.target) || !(event.ctrlKey || event.metaKey)) {
          return;
        }
        if (event.key.toLowerCase() === "c") {
          event.preventDefault();
          store.actions.copySelectedSection();
          store.actions.setFeedback("Section copied.");
        } else if (event.key.toLowerCase() === "v") {
          event.preventDefault();
          store.actions.pasteCopiedSection();
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Copied section pasted.");
        } else if (event.key.toLowerCase() === "d") {
          event.preventDefault();
          store.actions.duplicateSelectedSection();
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Section duplicated.");
        }
      });
    },

    render: function render(state) {
      var selectedSection = getSelectedSection(state);
      var selectedElement = getSelectedElement(state);
      var hasSelection = Boolean(selectedSection);
      var locked = hasSelection && isLocked(state, selectedSection.id);
      var groupIds = state.ui.selection && Array.isArray(state.ui.selection.groupIds) ? state.ui.selection.groupIds : [];

      if (dom.selectionToolbar) {
        dom.selectionToolbar.hidden = !hasSelection;
        dom.selectionToolbar.classList.toggle("is-locked", locked);
      }
      updateButtons(dom, hasSelection, locked);

      if (dom.selectedLabel) {
        dom.selectedLabel.textContent = hasSelection
          ? (selectedElement && groupIds.length === 1 ? (selectedElement.label || selectedSection.title || selectedSection.type || "Section") : (selectedSection.title || selectedSection.type || "Section"))
          : "Select a section";
      }

      if (dom.selectedComponent) {
        dom.selectedComponent.textContent = hasSelection
          ? (groupIds.length > 1
            ? (groupIds.length + " layers selected")
            : (selectedElement ? (selectedElement.type || "Element") + " target" : (selectedSection.eyebrow || selectedSection.type || "Section")))
          : "Choose a layer or drop a component to start editing.";
      }

      if (dom.selectionChip) {
        dom.selectionChip.textContent = hasSelection
          ? (groupIds.length > 1 ? (groupIds.length + " layers selected") : ("Selected: " + (selectedSection.title || selectedSection.type || "Section")))
          : "Select a section in the layers panel.";
      }

      if (dom.selectionStatus) {
        dom.selectionStatus.textContent = hasSelection
          ? (groupIds.length > 1 ? ("Editing " + groupIds.length + " layers") : ((locked ? "Locked " : "Editing ") + (selectedSection.title || selectedSection.type || "section")))
          : "No section selected";
      }

      if (dom.selectionStatusDisplay) {
        dom.selectionStatusDisplay.textContent = hasSelection
          ? (groupIds.length > 1 ? ("Editing " + groupIds.length + " layers") : ((locked ? "Locked " : "Editing ") + (selectedSection.title || selectedSection.type || "section")))
          : "No section selected";
      }

      if (dom.root) {
        dom.root.classList.toggle("has-builder-selection", hasSelection);
        dom.root.classList.toggle("has-builder-multi-selection", groupIds.length > 1);
      }
    },
  };
}
