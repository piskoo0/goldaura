export function createCanvasModule(core) {
  var dom = core.dom;
  var store = core.store;
  var spaceHeld = false;
  var isPanning = false;
  var panBinding = null;

  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }

  function isTypingTarget(target) {
    return target && (target.closest("input, textarea, select") || target.isContentEditable);
  }

  function setSidebarWidth(side, width) {
    var cssVariable = side === "left" ? "--builder-left-width" : "--builder-right-width";
    dom.root.style.setProperty(cssVariable, String(width) + "px");
  }

  function getNumericZoom(value) {
    var parsed = parseFloat(value || "1");
    return Number.isFinite(parsed) ? parsed : 1;
  }

  function getFitZoom() {
    var state = store.getState();
    var baseWidth = state.ui.currentDevice === "tablet" ? 768 : state.ui.currentDevice === "mobile" ? 390 : 1280;
    return dom.previewViewport ? clamp((dom.previewViewport.clientWidth - 72) / baseWidth, 0.35, 1.5) : 1;
  }

  function setPanState(active) {
    isPanning = active;
    dom.root.classList.toggle("is-builder-panning", active);
  }

  function startPan(event) {
    if (!dom.previewViewport) {
      return;
    }
    if (panBinding) {
      stopPan();
    }
    event.preventDefault();
    var startX = event.clientX;
    var startY = event.clientY;
    var initialLeft = dom.previewViewport.scrollLeft;
    var initialTop = dom.previewViewport.scrollTop;
    setPanState(true);
    panBinding = {
      onMove: function onMove(moveEvent) {
        dom.previewViewport.scrollLeft = initialLeft - (moveEvent.clientX - startX);
        dom.previewViewport.scrollTop = initialTop - (moveEvent.clientY - startY);
      },
      onUp: function onUp() {
        stopPan();
      },
    };
    window.addEventListener("pointermove", panBinding.onMove);
    window.addEventListener("pointerup", panBinding.onUp);
  }

  function stopPan() {
    setPanState(false);
    if (!panBinding) {
      return;
    }
    window.removeEventListener("pointermove", panBinding.onMove);
    window.removeEventListener("pointerup", panBinding.onUp);
    panBinding = null;
  }

  function setZoom(value) {
    store.actions.setZoom(value);
  }

  function zoomBy(delta) {
    var currentZoom = store.getState().ui.currentZoom;
    var baseZoom = currentZoom === "fit" ? getFitZoom() : getNumericZoom(currentZoom);
    var nextZoom = clamp(baseZoom + delta, 0.35, 2);
    setZoom(String(nextZoom.toFixed(2)));
  }

  function bindViewportInteractions() {
    if (!dom.previewViewport) {
      return;
    }

    dom.previewViewport.addEventListener("wheel", function (event) {
      if (isTypingTarget(event.target)) {
        return;
      }
      event.preventDefault();
      var intensity = event.ctrlKey || event.metaKey ? 0.1 : 0.07;
      zoomBy(event.deltaY < 0 ? intensity : -intensity);
    }, { passive: false });

    dom.previewViewport.addEventListener("pointerdown", function (event) {
      if (event.button === 1 || spaceHeld) {
        startPan(event);
      }
    });
  }

  function bindKeyboard() {
    document.addEventListener("keydown", function (event) {
      if (isTypingTarget(event.target)) {
        return;
      }
      if (event.code === "Space") {
        spaceHeld = true;
        dom.root.classList.add("is-builder-space-mode");
      }
      if ((event.ctrlKey || event.metaKey) && (event.key === "=" || event.key === "+")) {
        event.preventDefault();
        zoomBy(0.1);
      }
      if ((event.ctrlKey || event.metaKey) && event.key === "-") {
        event.preventDefault();
        zoomBy(-0.1);
      }
      if ((event.ctrlKey || event.metaKey) && event.key === "0") {
        event.preventDefault();
        setZoom("fit");
      }
    });

    document.addEventListener("keyup", function (event) {
      if (event.code === "Space") {
        spaceHeld = false;
        dom.root.classList.remove("is-builder-space-mode");
        stopPan();
      }
    });
  }

  function bindSidebarResizers() {
    dom.resizers.forEach(function (handle) {
      handle.addEventListener("pointerdown", function (event) {
        var side = handle.getAttribute("data-builder-resizer");
        var startX = event.clientX;
        var panel = side === "left"
          ? dom.root.querySelector(".builder-rail--left")
          : dom.root.querySelector(".builder-rail--right");
        var fallbackWidth = side === "left" ? 280 : 320;
        var initialWidth = panel ? panel.getBoundingClientRect().width : fallbackWidth;

        function onMove(moveEvent) {
          var delta = moveEvent.clientX - startX;
          var width = side === "left" ? initialWidth + delta : initialWidth - delta;
          setSidebarWidth(side, clamp(width, 240, 420));
        }

        function onUp() {
          window.removeEventListener("pointermove", onMove);
          window.removeEventListener("pointerup", onUp);
        }

        window.addEventListener("pointermove", onMove);
        window.addEventListener("pointerup", onUp);
      });
    });
  }

  return {
    mount: function mount() {
      dom.zoomButtons.forEach(function (button) {
        button.addEventListener("click", function () {
          setZoom(button.getAttribute("data-builder-zoom-value") || "1");
        });
      });

      if (dom.gridToggle) {
        dom.gridToggle.addEventListener("click", function () {
          store.actions.toggleCanvasGrid();
        });
      }

      bindViewportInteractions();
      bindKeyboard();
      bindSidebarResizers();
    },

    render: function render(state) {
      if (dom.gridToggle) {
        dom.gridToggle.classList.toggle("is-active", state.ui.showCanvasGrid !== false);
      }
      if (dom.root) {
        dom.root.classList.toggle("is-grid-hidden", state.ui.showCanvasGrid === false);
      }
      if (dom.previewViewport) {
        dom.previewViewport.classList.toggle("is-zoom-mode", true);
      }
    },
  };
}
