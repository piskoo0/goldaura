export function createSidebarModule(core) {
  var dom = core.dom;

  function setActivePanel(panel) {
    var targetPanel = panel || "pages";

    dom.sidebarTabs.forEach(function (tab) {
      var isActive = tab.getAttribute("data-builder-sidebar-tab") === targetPanel;
      tab.classList.toggle("is-active", isActive);
      tab.setAttribute("aria-selected", isActive ? "true" : "false");
    });

    dom.sidebarSections.forEach(function (section) {
      var isActive = section.getAttribute("data-builder-sidebar-section") === targetPanel;
      section.classList.toggle("is-active", isActive);
      section.hidden = !isActive;
      section.setAttribute("aria-expanded", isActive ? "true" : "false");
    });
  }

  return {
    mount: function mount() {
      if (!dom.sidebarTabs.length || !dom.sidebarSections.length) {
        return;
      }

      dom.sidebarTabs.forEach(function (tab) {
        tab.addEventListener("click", function () {
          setActivePanel(tab.getAttribute("data-builder-sidebar-tab") || "pages");
        });
      });

      setActivePanel("pages");
    },
  };
}
