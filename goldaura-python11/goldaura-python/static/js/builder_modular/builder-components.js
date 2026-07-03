function getVisibleComponents(state) {
  var query = String(state.ui.componentSearchQuery || "").toLowerCase().trim();
  var category = state.ui.currentComponentCategory || "all";
  var favorites = state.ui.favoriteComponents || [];
  return (state.collections.components || []).filter(function (component) {
    if (category === "favorites" && favorites.indexOf(component.key) < 0) {
      return false;
    }
    if (category !== "all" && category !== "favorites" && component.category !== category) {
      return false;
    }
    if (!query) {
      return true;
    }
    return [component.name, component.category, component.description].some(function (value) {
      return String(value || "").toLowerCase().indexOf(query) >= 0;
    });
  });
}

function getComponentCategories(components) {
  var seen = {};
  return (components || []).reduce(function (categories, component) {
    var category = component.category || "Custom";
    if (!seen[category]) {
      seen[category] = true;
      categories.push(category);
    }
    return categories;
  }, []);
}

function renderCategoryButton(label, value, isActive, count) {
  return [
    '<button type="button" class="builder-component-category' + (isActive ? " is-active" : "") + '" data-builder-component-category="' + value + '">',
    '<span>' + label + "</span>",
    '<strong>' + count + "</strong>",
    "</button>",
  ].join("");
}

function renderComponentCard(component, state) {
  var favorites = state.ui.favoriteComponents || [];
  var isFavorite = favorites.indexOf(component.key) >= 0;
  return [
    '<article class="builder-component-card" data-component-key="' + component.key + '" draggable="true">',
    '<button type="button" class="builder-component-card__favorite' + (isFavorite ? " is-active" : "") + '" data-component-favorite="' + component.key + '" aria-label="Favorite ' + component.name + '"><i class="bi ' + (isFavorite ? "bi-star-fill" : "bi-star") + '"></i></button>',
    '<button type="button" class="builder-component-card__insert" data-component-insert="' + component.key + '">',
    '<span class="builder-component-card__icon"><i class="bi ' + (component.icon || "bi-square") + '"></i></span>',
    '<div class="builder-component-card__copy">',
    "<strong>" + component.name + "</strong>",
    "<p>" + component.description + "</p>",
    "<span>" + component.category + "</span>",
    "</div>",
    "</button>",
    "</article>",
  ].join("");
}

export function createComponentsModule(core) {
  var dom = core.dom;
  var store = core.store;

  function insertComponent(componentKey) {
    var selection = store.getState().ui.selection;
    store.actions.insertSectionFromComponent(componentKey, selection.sectionId || "", selection.sectionId ? "after" : "append");
    store.actions.pushHistorySnapshot();
    store.actions.setFeedback("Component inserted.");
  }

  return {
    mount: function mount() {
      if (dom.componentSearch) {
        dom.componentSearch.addEventListener("input", function () {
          store.actions.setComponentSearch(dom.componentSearch.value || "");
        });
      }

      if (dom.componentList) {
        dom.componentList.addEventListener("click", function (event) {
          var favoriteButton = event.target.closest("[data-component-favorite]");
          if (favoriteButton) {
            store.actions.toggleComponentFavorite(favoriteButton.getAttribute("data-component-favorite") || "");
            return;
          }
          var insertButton = event.target.closest("[data-component-insert]");
          if (!insertButton) {
            return;
          }
          insertComponent(insertButton.getAttribute("data-component-insert") || "");
        });

        dom.componentList.addEventListener("dragstart", function (event) {
          var button = event.target.closest("[data-component-key]");
          if (!button || !event.dataTransfer) {
            return;
          }
          var componentKey = button.getAttribute("data-component-key") || "";
          event.dataTransfer.effectAllowed = "copy";
          event.dataTransfer.setData("application/x-builder-component", componentKey);
          if (dom.dragGhost) {
            dom.dragGhost.hidden = false;
            dom.dragGhost.textContent = button.querySelector("strong") ? button.querySelector("strong").textContent : "Component";
            event.dataTransfer.setDragImage(dom.dragGhost, 20, 20);
          }
        });

        dom.componentList.addEventListener("dragend", function () {
          if (dom.dragGhost) {
            dom.dragGhost.hidden = true;
            dom.dragGhost.textContent = "";
          }
        });
      }

      if (dom.componentCategories) {
        dom.componentCategories.addEventListener("click", function (event) {
          var button = event.target.closest("[data-builder-component-category]");
          if (!button) {
            return;
          }
          store.actions.setComponentCategory(button.getAttribute("data-builder-component-category") || "all");
        });
      }
    },

    render: function render(state) {
      var visibleComponents = getVisibleComponents(state);
      var allComponents = state.collections.components || [];
      var categories = getComponentCategories(allComponents);

      if (dom.componentCategories) {
        var favorites = state.ui.favoriteComponents || [];
        var categoryButtons = [
          renderCategoryButton("All", "all", state.ui.currentComponentCategory === "all", allComponents.length),
          renderCategoryButton("Favorites", "favorites", state.ui.currentComponentCategory === "favorites", favorites.length),
        ].concat(categories.map(function (category) {
          var count = allComponents.filter(function (component) { return component.category === category; }).length;
          return renderCategoryButton(category, category, state.ui.currentComponentCategory === category, count);
        }));
        dom.componentCategories.innerHTML = categoryButtons.join("");
      }

      if (dom.componentList) {
        dom.componentList.innerHTML = visibleComponents.length
          ? visibleComponents.map(function (component) { return renderComponentCard(component, state); }).join("")
          : '<div class="builder-empty-card"><h4>No components found</h4><p>Try a broader search term.</p></div>';
      }
    },
  };
}
