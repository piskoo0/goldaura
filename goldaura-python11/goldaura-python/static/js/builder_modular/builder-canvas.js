export function createCanvasModule(core) {
  var dom = core.dom;

  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }

  function setSidebarWidth(side, width) {
    var cssVariable = side === "left" ? "--builder-left-width" : "--builder-right-width";
    dom.root.style.setProperty(cssVariable, String(width) + "px");
  }

  return {
    mount: function mount() {
      dom.zoomButtons.forEach(function (button) {
        button.addEventListener("click", function () {
          core.store.actions.setZoom(button.getAttribute("data-builder-zoom-value") || "1");
        });
      });

      dom.resizers.forEach(function (handle) {
        handle.addEventListener("pointerdown", function (event) {
          var side = handle.getAttribute("data-builder-resizer");
          var startX = event.clientX;
          var initialWidth = side === "left"
            ? parseFloat(getComputedStyle(dom.root).getPropertyValue("--builder-left-width")) || 310
            : parseFloat(getComputedStyle(dom.root).getPropertyValue("--builder-right-width")) || 340;

          function onMove(moveEvent) {
            var delta = moveEvent.clientX - startX;
            var width = side === "left" ? initialWidth + delta : initialWidth - delta;
            setSidebarWidth(side, clamp(width, 260, 420));
          }

          function onUp() {
            window.removeEventListener("pointermove", onMove);
            window.removeEventListener("pointerup", onUp);
          }

          window.addEventListener("pointermove", onMove);
          window.addEventListener("pointerup", onUp);
        });
      });
    },
  };
}
