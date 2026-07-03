var STORAGE_KEY = "gold-aura-builder-reusables";

var TEMPLATE_LIBRARY = [
  {
    key: "template-luxury",
    name: "Luxury Launch",
    category: "Luxury",
    description: "Editorial hero, product spotlight, testimonials, and premium newsletter flow.",
    icon: "bi-gem",
    recipe: ["hero-banner", "product-grid", "testimonial-strip", "newsletter-signup"],
  },
  {
    key: "template-jewelry",
    name: "Jewelry Maison",
    category: "Jewelry",
    description: "High-trust storytelling for collections, craftsmanship, and concierge conversion.",
    icon: "bi-brilliance",
    recipe: ["hero-banner", "feature-grid", "gallery-showcase", "contact-form"],
  },
  {
    key: "template-fashion",
    name: "Fashion Editorial",
    category: "Fashion",
    description: "Runway-style layout with statement blocks and collection callouts.",
    icon: "bi-stars",
    recipe: ["hero-banner", "split-content", "collection-grid", "newsletter-signup"],
  },
  {
    key: "template-cosmetics",
    name: "Cosmetics Ritual",
    category: "Cosmetics",
    description: "Beauty storytelling with benefits, routine sections, and social proof.",
    icon: "bi-droplet-half",
    recipe: ["hero-banner", "feature-grid", "faq-list", "newsletter-signup"],
  },
  {
    key: "template-electronics",
    name: "Electronics Reveal",
    category: "Electronics",
    description: "Sleek launch page with specs, comparisons, and high-intent product CTA.",
    icon: "bi-cpu",
    recipe: ["hero-banner", "feature-grid", "product-grid", "contact-form"],
  },
  {
    key: "template-home",
    name: "Home Atmosphere",
    category: "Home",
    description: "Warm editorial sections for collections, lookbooks, and appointment booking.",
    icon: "bi-house-heart",
    recipe: ["hero-banner", "gallery-showcase", "split-content", "contact-form"],
  },
];

function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function loadReusables() {
  try {
    var payload = window.localStorage.getItem(STORAGE_KEY);
    return payload ? JSON.parse(payload) : [];
  } catch (_error) {
    return [];
  }
}

function saveReusables(items) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items || []));
  } catch (_error) {
    return;
  }
}

function getComponentCategories(state) {
  var seen = {};
  var categories = ["all", "favorites", "reusable", "templates"];
  (state.collections.components || []).forEach(function (component) {
    var category = component.category || "Custom";
    if (!seen[category]) {
      seen[category] = true;
      categories.push(category);
    }
  });
  return categories;
}

function filterItems(state) {
  var query = String(state.ui.componentSearchQuery || "").toLowerCase().trim();
  var category = state.ui.currentComponentCategory || "all";
  var componentFavorites = state.ui.favoriteComponents || [];
  var reusableFavorites = state.ui.favoriteReusableIds || [];
  var reusableItems = state.ui.reusableComponents || [];

  var components = (state.collections.components || []).filter(function (component) {
    if (category === "favorites") {
      return componentFavorites.indexOf(component.key) >= 0;
    }
    if (category !== "all" && category !== "reusable" && category !== "templates" && category !== "favorites" && component.category !== category) {
      return false;
    }
    if (category === "reusable" || category === "templates") {
      return false;
    }
    if (!query) {
      return true;
    }
    return [component.name, component.category, component.description].some(function (value) {
      return String(value || "").toLowerCase().indexOf(query) >= 0;
    });
  }).map(function (component) {
    return {
      kind: "component",
      id: component.key,
      name: component.name,
      category: component.category,
      description: component.description,
      icon: component.icon || "bi-square",
      favorite: componentFavorites.indexOf(component.key) >= 0,
      payload: component,
    };
  });

  var reusables = reusableItems.filter(function (item) {
    if (category === "favorites" && reusableFavorites.indexOf(item.id) < 0) {
      return false;
    }
    if (category !== "all" && category !== "favorites" && category !== "reusable") {
      return false;
    }
    if (!query) {
      return true;
    }
    return [item.name, item.section && item.section.title, item.section && item.section.type].some(function (value) {
      return String(value || "").toLowerCase().indexOf(query) >= 0;
    });
  }).map(function (item) {
    return {
      kind: "reusable",
      id: item.id,
      name: item.name,
      category: "Reusable",
      description: (item.section && item.section.body) || "Saved from your live canvas and ready to reuse.",
      icon: "bi-collection",
      favorite: reusableFavorites.indexOf(item.id) >= 0,
      payload: item,
    };
  });

  var templates = TEMPLATE_LIBRARY.filter(function (item) {
    if (category !== "all" && category !== "templates" && category !== item.category) {
      return false;
    }
    if (!query) {
      return true;
    }
    return [item.name, item.category, item.description].some(function (value) {
      return String(value || "").toLowerCase().indexOf(query) >= 0;
    });
  }).map(function (item) {
    return {
      kind: "template",
      id: item.key,
      name: item.name,
      category: item.category,
      description: item.description,
      icon: item.icon,
      favorite: false,
      payload: item,
    };
  });

  return components.concat(reusables, templates);
}

function renderCategoryButton(label, value, isActive, count) {
  return [
    '<button type="button" class="builder-component-category' + (isActive ? " is-active" : "") + '" data-builder-component-category="' + value + '">',
    "<span>" + label + "</span>",
    "<strong>" + count + "</strong>",
    "</button>",
  ].join("");
}

function renderItemCard(item) {
  var badge = item.kind === "template" ? "Template" : item.kind === "reusable" ? "Reusable" : item.category;
  var insertLabel = item.kind === "template" ? "Use template" : item.kind === "reusable" ? "Insert reusable" : "Insert";
  return [
    '<article class="builder-component-card builder-component-card--' + item.kind + '" data-library-kind="' + item.kind + '" data-library-id="' + item.id + '" draggable="true">',
    item.kind === "template"
      ? '<span class="builder-component-card__template-badge">' + escapeHtml(badge) + "</span>"
      : '<button type="button" class="builder-component-card__favorite' + (item.favorite ? " is-active" : "") + '" data-library-favorite="' + item.id + '" data-library-kind="' + item.kind + '" aria-label="Favorite ' + escapeHtml(item.name) + '"><i class="bi ' + (item.favorite ? "bi-star-fill" : "bi-star") + '"></i></button>',
    '<button type="button" class="builder-component-card__insert" data-library-insert="' + item.id + '" data-library-kind="' + item.kind + '">',
    '<span class="builder-component-card__icon"><i class="bi ' + escapeHtml(item.icon || "bi-square") + '"></i></span>',
    '<div class="builder-component-card__copy">',
    "<strong>" + escapeHtml(item.name) + "</strong>",
    "<p>" + escapeHtml(item.description || "") + "</p>",
    "<span>" + escapeHtml(badge) + "</span>",
    "</div>",
    '<span class="builder-component-card__cta">' + insertLabel + "</span>",
    "</button>",
    item.kind === "reusable"
      ? '<div class="builder-component-card__reusable-actions"><button type="button" data-library-rename="' + item.id + '"><i class="bi bi-pencil-square"></i><span>Rename</span></button><button type="button" data-library-sync="' + item.id + '"><i class="bi bi-arrow-repeat"></i><span>Update all</span></button></div>'
      : "",
    "</article>",
  ].join("");
}

function renderEmptyState(state) {
  var hasSelection = Boolean(state.ui.selection && state.ui.selection.sectionId);
  return [
    '<div class="builder-empty-card builder-empty-card--illustrated">',
    '<div class="builder-empty-card__icon"><i class="bi bi-grid-1x2"></i></div>',
    "<h4>Build from polished starting points</h4>",
    "<p>Browse templates, insert sections, or save the current canvas selection as a reusable component for later.</p>",
    '<div class="builder-empty-card__actions">',
    hasSelection
      ? '<button type="button" class="builder-toolbar__button builder-toolbar__button--accent" data-builder-save-reusable>Save current section</button>'
      : '<button type="button" class="builder-toolbar__button builder-toolbar__button--accent" data-builder-open-ai>Generate with AI</button>',
    '<button type="button" class="builder-toolbar__button" data-builder-component-category="templates">Browse templates</button>',
    "</div>",
    "</div>",
  ].join("");
}

export function createComponentsModule(core) {
  var dom = core.dom;
  var store = core.store;
  var saveReusableButton = core.root.querySelector("[data-builder-save-reusable]");
  var lastSavedSnapshot = "";

  function syncReusablesToStorage() {
    saveReusables(store.getState().ui.reusableComponents || []);
  }

  function hydrateReusables() {
    var saved = loadReusables();
    if (!saved.length) {
      return;
    }
    store.getState().ui.reusableComponents = saved;
    store.getState().ui.favoriteReusableIds = saved.filter(function (item) { return item.favorite; }).map(function (item) { return item.id; });
  }

  function insertTemplate(template) {
    if (!template || !Array.isArray(template.recipe)) {
      return;
    }
    var selection = store.getState().ui.selection || {};
    template.recipe.forEach(function (componentKey, index) {
      store.actions.insertSectionFromComponent(componentKey, index === 0 ? selection.sectionId : "", index === 0 && selection.sectionId ? "after" : "append");
    });
    store.actions.pushHistorySnapshot();
    store.actions.setFeedback(template.name + " inserted into the canvas.");
  }

  function insertItem(kind, id) {
    var selection = store.getState().ui.selection || {};
    if (kind === "reusable") {
      store.actions.insertReusableComponent(id, selection.sectionId || "", selection.sectionId ? "after" : "append");
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Reusable section inserted.");
      return;
    }
    if (kind === "template") {
      var template = TEMPLATE_LIBRARY.find(function (item) { return item.key === id; });
      insertTemplate(template);
      return;
    }
    store.actions.insertSectionFromComponent(id, selection.sectionId || "", selection.sectionId ? "after" : "append");
    store.actions.pushHistorySnapshot();
    store.actions.setFeedback("Component inserted.");
  }

  function saveSelectionAsReusable() {
    var state = store.getState();
    var selectedSection = (state.builderState.data.sections || []).find(function (section) {
      return section.id === (state.ui.selection && state.ui.selection.sectionId);
    });
    if (!selectedSection) {
      store.actions.setFeedback("Select a section before saving it as reusable.");
      return;
    }
    var name = window.prompt("Reusable component name", selectedSection.title || selectedSection.eyebrow || "Reusable section");
    if (!name) {
      return;
    }
    store.actions.saveSelectionAsReusable(name);
    syncReusablesToStorage();
    store.actions.setComponentCategory("reusable");
    store.actions.setFeedback("Reusable component saved.");
  }

  return {
    mount: function mount() {
      hydrateReusables();

      if (dom.componentSearch) {
        dom.componentSearch.addEventListener("input", function () {
          store.actions.setComponentSearch(dom.componentSearch.value || "");
        });
      }

      if (saveReusableButton) {
        saveReusableButton.addEventListener("click", function () {
          saveSelectionAsReusable();
        });
      }

      if (dom.componentList) {
        dom.componentList.addEventListener("click", function (event) {
          var saveButton = event.target.closest("[data-builder-save-reusable]");
          if (saveButton) {
            saveSelectionAsReusable();
            return;
          }
          var openAiButton = event.target.closest("[data-builder-open-ai]");
          if (openAiButton) {
            store.actions.setFeedback("Use the AI Assistant in the left rail to generate sections and copy.");
            return;
          }
          var favoriteButton = event.target.closest("[data-library-favorite]");
          if (favoriteButton) {
            var favoriteKind = favoriteButton.getAttribute("data-library-kind");
            var favoriteId = favoriteButton.getAttribute("data-library-favorite") || "";
            if (favoriteKind === "reusable") {
              store.actions.toggleReusableFavorite(favoriteId);
              syncReusablesToStorage();
            } else {
              store.actions.toggleComponentFavorite(favoriteId);
            }
            return;
          }
          var renameButton = event.target.closest("[data-library-rename]");
          if (renameButton) {
            var reusableId = renameButton.getAttribute("data-library-rename") || "";
            var current = (store.getState().ui.reusableComponents || []).find(function (item) { return item.id === reusableId; });
            var nextName = window.prompt("Rename reusable component", current && current.name ? current.name : "Reusable section");
            if (nextName) {
              store.actions.renameReusableComponent(reusableId, nextName);
              syncReusablesToStorage();
              store.actions.setFeedback("Reusable component renamed.");
            }
            return;
          }
          var syncButton = event.target.closest("[data-library-sync]");
          if (syncButton) {
            store.actions.updateReusableInstances(syncButton.getAttribute("data-library-sync") || "");
            syncReusablesToStorage();
            store.actions.pushHistorySnapshot();
            store.actions.setFeedback("Reusable instances updated across the page.");
            return;
          }
          var insertButton = event.target.closest("[data-library-insert]");
          if (!insertButton) {
            return;
          }
          insertItem(insertButton.getAttribute("data-library-kind") || "component", insertButton.getAttribute("data-library-insert") || "");
        });

        dom.componentList.addEventListener("dragstart", function (event) {
          var card = event.target.closest("[data-library-id]");
          if (!card || !event.dataTransfer) {
            return;
          }
          var kind = card.getAttribute("data-library-kind") || "component";
          var id = card.getAttribute("data-library-id") || "";
          event.dataTransfer.effectAllowed = "copy";
          if (kind === "reusable") {
            event.dataTransfer.setData("application/x-builder-reusable", id);
          } else {
            event.dataTransfer.setData("application/x-builder-component", id);
          }
          if (dom.dragGhost) {
            dom.dragGhost.hidden = false;
            dom.dragGhost.textContent = card.querySelector("strong") ? card.querySelector("strong").textContent : "Component";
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
      var serializedReusables = JSON.stringify(state.ui.reusableComponents || []);
      if (serializedReusables !== lastSavedSnapshot) {
        saveReusables(state.ui.reusableComponents || []);
        lastSavedSnapshot = serializedReusables;
      }
      var visibleItems = filterItems(state);
      var categoryMap = {
        all: (state.collections.components || []).length + (state.ui.reusableComponents || []).length + TEMPLATE_LIBRARY.length,
        favorites: (state.ui.favoriteComponents || []).length + (state.ui.favoriteReusableIds || []).length,
        reusable: (state.ui.reusableComponents || []).length,
        templates: TEMPLATE_LIBRARY.length,
      };

      if (dom.componentCategories) {
        dom.componentCategories.innerHTML = getComponentCategories(state).map(function (category) {
          var label = category === "all"
            ? "All"
            : category === "favorites"
              ? "Favorites"
              : category === "reusable"
                ? "Reusable"
                : category === "templates"
                  ? "Templates"
                  : category;
          var count = Object.prototype.hasOwnProperty.call(categoryMap, category)
            ? categoryMap[category]
            : (state.collections.components || []).filter(function (component) { return component.category === category; }).length;
          return renderCategoryButton(label, category, state.ui.currentComponentCategory === category, count);
        }).join("");
      }

      if (dom.componentList) {
        dom.componentList.innerHTML = visibleItems.length
          ? visibleItems.map(renderItemCard).join("")
          : renderEmptyState(state);
      }
    },
  };
}
