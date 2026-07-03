export function createDragDropModule(core) {
  var dom = core.dom;
  var store = core.store;

  function hideDropIndicator() {
    if (dom.dropIndicator) {
      dom.dropIndicator.hidden = true;
    }
    if (dom.previewSurface) {
      dom.previewSurface.hidden = true;
    }
    dom.root.classList.remove("is-builder-dragging");
  }

  return {
    mount: function mount() {
      if (!dom.previewSurface) {
        return;
      }

      document.addEventListener("dragover", function (event) {
        if (!event.dataTransfer) {
          return;
        }
        if (Array.prototype.indexOf.call(event.dataTransfer.types, "application/x-builder-component") < 0) {
          return;
        }
        event.preventDefault();
        dom.root.classList.add("is-builder-dragging");
        dom.previewSurface.hidden = false;
        if (dom.dropIndicator) {
          dom.dropIndicator.hidden = false;
        }
      });

      document.addEventListener("dragend", hideDropIndicator);
      document.addEventListener("drop", function () {
        hideDropIndicator();
      });

      dom.previewSurface.addEventListener("dragover", function (event) {
        event.preventDefault();
        if (event.dataTransfer) {
          event.dataTransfer.dropEffect = "copy";
        }
      });

      dom.previewSurface.addEventListener("drop", function (event) {
        event.preventDefault();
        if (!event.dataTransfer) {
          return;
        }
        var componentKey = event.dataTransfer.getData("application/x-builder-component");
        if (!componentKey) {
          return;
        }
        var selection = store.getState().ui.selection;
        store.actions.insertSectionFromComponent(componentKey, selection.sectionId || "", selection.sectionId ? "after" : "append");
        store.actions.pushHistorySnapshot();
        store.actions.setFeedback("Component dropped into the canvas.");
        hideDropIndicator();
      });
    },
  };
}
