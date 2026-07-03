function escapeHtml(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function isTypingTarget(target) {
  return target && (target.closest("input, textarea, select") || target.isContentEditable);
}

function getGlobalStyleConfig(dom) {
  if (!dom.globalStyles) {
    return {};
  }
  return Array.prototype.reduce.call(dom.globalStyles.querySelectorAll("[data-builder-global-field]"), function (config, field) {
    config[field.getAttribute("data-builder-global-field")] = field.value || "";
    return config;
  }, {});
}

function getOnboardingSteps() {
  return [
    {
      title: "Add your first section",
      body: "Open Components or press / on the canvas to insert a section instantly.",
    },
    {
      title: "Edit directly on the canvas",
      body: "Double-click text to edit in place and use the floating toolbar for formatting.",
    },
    {
      title: "Generate with AI",
      body: "Use the AI Assistant to create hero sections, homepages, SEO copy, and luxury product text.",
    },
    {
      title: "Publish when ready",
      body: "Save drafts anytime and publish through the existing GOLD Aura workflow when the page is approved.",
    },
  ];
}

export function createToolbarModule(core) {
  var dom = core.dom;
  var store = core.store;
  var api = core.api;
  var previousFocus = null;

  function persist(mode) {
    var state = store.getState();
    var pageKey = state.builderState.page && state.builderState.page.page_key;
    if (!pageKey) {
      store.actions.setFeedback("No active page selected.");
      return;
    }

    var payload = {
      data: state.builderState.data,
      seo: state.builderState.seo,
      note: mode === "publish" ? "Published from modular builder" : "Saved from modular builder",
    };

    store.actions.setFeedback(mode === "publish" ? "Publishing changes..." : "Saving draft...");

    var request = mode === "publish"
      ? api.publishPage(pageKey, payload)
      : api.saveDraft(pageKey, payload);

    request
      .then(function (response) {
        store.actions.loadPagePayload(response, { resetHistory: true });
        store.actions.setFeedback(mode === "publish" ? "Changes published." : "Draft saved.");
      })
      .catch(function () {
        store.actions.setFeedback(mode === "publish" ? "Publish failed." : "Save failed.");
      });
  }

  function loadPage(pageKey) {
    if (!pageKey) {
      return;
    }
    store.actions.setFeedback("Loading page...");
    store.actions.setPreviewLoading(true);
    api.loadPage(pageKey)
      .then(function (payload) {
        store.actions.loadPagePayload(payload, { resetHistory: true });
        store.actions.setFeedback("Page loaded.");
      })
      .catch(function () {
        store.actions.setFeedback("Unable to load page.");
      })
      .finally(function () {
        store.actions.setPreviewLoading(false);
      });
  }

  function executeCommandResult(type, value) {
    if (type === "page") {
      loadPage(value);
      store.actions.setCommandPaletteOpen(false);
      return;
    }
    if (type === "component") {
      var selection = store.getState().ui.selection || {};
      store.actions.insertSectionFromComponent(value, selection.sectionId || "", selection.sectionId ? "after" : "append");
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Component inserted.");
      store.actions.setCommandPaletteOpen(false);
      return;
    }
    if (type === "reusable") {
      var reusableSelection = store.getState().ui.selection || {};
      store.actions.insertReusableComponent(value, reusableSelection.sectionId || "", reusableSelection.sectionId ? "after" : "append");
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Reusable section inserted.");
      store.actions.setCommandPaletteOpen(false);
      return;
    }
    if (type === "asset") {
      store.actions.applyAssetToSelection(value);
      store.actions.pushHistorySnapshot();
      store.actions.setFeedback("Asset applied to the current selection.");
      store.actions.setCommandPaletteOpen(false);
      return;
    }
    if (type === "action") {
      if (value === "save") {
        persist("draft");
      } else if (value === "publish") {
        persist("publish");
      } else if (value === "undo") {
        store.actions.undo();
      } else if (value === "redo") {
        store.actions.redo();
      } else if (value === "fit") {
        store.actions.setZoom("fit");
      } else if (value === "ai-hero") {
        store.actions.insertAiSection("hero");
        store.actions.pushHistorySnapshot();
      } else if (value === "save-reusable") {
        var state = store.getState();
        var selectedSection = (state.builderState.data.sections || []).find(function (section) {
          return section.id === (state.ui.selection && state.ui.selection.sectionId);
        });
        if (selectedSection) {
          store.actions.saveSelectionAsReusable(selectedSection.title || selectedSection.eyebrow || "Reusable section");
          store.actions.setFeedback("Reusable component saved.");
        } else {
          store.actions.setFeedback("Select a section before saving it as reusable.");
        }
      }
      store.actions.setCommandPaletteOpen(false);
    }
  }

  function renderCommandResults(state) {
    if (!dom.commandResults) {
      return;
    }
    var query = String(state.ui.commandSearchQuery || "").toLowerCase().trim();
    var pages = (state.collections.pages || []).map(function (page) {
      return {
        type: "page",
        value: page.page_key,
        title: page.title,
        meta: page.rule || page.page_key,
        icon: "bi-file-earmark-text",
      };
    });
    var components = (state.collections.components || []).map(function (component) {
      return {
        type: "component",
        value: component.key,
        title: component.name,
        meta: component.category,
        icon: component.icon || "bi-square",
      };
    });
    var reusables = (state.ui.reusableComponents || []).map(function (item) {
      return {
        type: "reusable",
        value: item.id,
        title: item.name,
        meta: "Reusable section",
        icon: "bi-collection",
      };
    });
    var assets = (state.collections.assets || []).slice(0, 20).map(function (asset) {
      return {
        type: "asset",
        value: asset.path || asset.url,
        title: asset.name,
        meta: asset.kind,
        icon: asset.kind === "video" ? "bi-camera-video" : "bi-image",
      };
    });
    var actions = [
      { type: "action", value: "save", title: "Save draft", meta: "Current page", icon: "bi-floppy" },
      { type: "action", value: "publish", title: "Publish page", meta: "Current page", icon: "bi-rocket-takeoff" },
      { type: "action", value: "undo", title: "Undo", meta: "History", icon: "bi-arrow-counterclockwise" },
      { type: "action", value: "redo", title: "Redo", meta: "History", icon: "bi-arrow-clockwise" },
      { type: "action", value: "fit", title: "Fit canvas", meta: "Workspace", icon: "bi-arrows-angle-expand" },
      { type: "action", value: "ai-hero", title: "Generate hero with AI", meta: "AI Assistant", icon: "bi-stars" },
      { type: "action", value: "save-reusable", title: "Save selected section as reusable", meta: "Component library", icon: "bi-bookmark-plus" },
    ];

    var results = pages.concat(components, reusables, assets, actions).filter(function (item) {
      if (!query) {
        return true;
      }
      return [item.title, item.meta, item.type].some(function (value) {
        return String(value || "").toLowerCase().indexOf(query) >= 0;
      });
    }).slice(0, 18);

    dom.commandResults.innerHTML = results.length
      ? results.map(function (item) {
          return [
            '<button type="button" class="builder-command-result" data-command-type="' + item.type + '" data-command-value="' + escapeHtml(item.value) + '">',
            '<span class="builder-command-result__icon"><i class="bi ' + escapeHtml(item.icon) + '"></i></span>',
            '<span class="builder-command-result__copy"><strong>' + escapeHtml(item.title) + "</strong><small>" + escapeHtml(item.meta) + "</small></span>",
            '<span class="builder-command-result__hint">' + escapeHtml(item.type) + "</span>",
            "</button>",
          ].join("");
        }).join("")
      : '<div class="builder-empty-card builder-empty-card--compact"><h4>No command results</h4><p>Search pages, assets, actions, and components.</p></div>';
  }

  function renderOnboarding(state) {
    if (!dom.onboarding || !dom.onboardingTitle || !dom.onboardingBody) {
      return;
    }
    var steps = getOnboardingSteps();
    var index = Math.max(0, Math.min(state.ui.onboardingStep || 0, steps.length - 1));
    var step = steps[index];
    dom.onboarding.hidden = Boolean(state.ui.onboardingDismissed);
    dom.onboarding.setAttribute("aria-hidden", state.ui.onboardingDismissed ? "true" : "false");
    dom.onboardingTitle.textContent = step.title;
    dom.onboardingBody.textContent = step.body;
  }

  return {
    mount: function mount() {
      dom.deviceButtons.forEach(function (button) {
        button.addEventListener("click", function () {
          store.actions.setDevice(button.getAttribute("data-builder-device") || "desktop");
        });
      });

      if (dom.saveButton) {
        dom.saveButton.addEventListener("click", function () {
          persist("draft");
        });
      }

      if (dom.publishButton) {
        dom.publishButton.addEventListener("click", function () {
          persist("publish");
        });
      }

      if (dom.aiActions) {
        dom.aiActions.addEventListener("click", function (event) {
          var button = event.target.closest("[data-builder-ai-action]");
          if (!button) {
            return;
          }
          var action = button.getAttribute("data-builder-ai-action") || "hero";
          store.actions.insertAiSection(action);
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("AI assistant applied " + action + " to the canvas.");
        });
      }

      if (dom.globalApply) {
        dom.globalApply.addEventListener("click", function () {
          store.actions.applyGlobalStyles(getGlobalStyleConfig(dom));
          store.actions.pushHistorySnapshot();
          store.actions.setFeedback("Global design system applied across the current page.");
        });
      }

      if (dom.commandSearch) {
        dom.commandSearch.addEventListener("input", function () {
          store.actions.setCommandSearch(dom.commandSearch.value || "");
        });
        dom.commandSearch.addEventListener("keydown", function (event) {
          if (event.key === "Escape") {
            event.preventDefault();
            store.actions.setCommandPaletteOpen(false);
            if (previousFocus && typeof previousFocus.focus === "function") {
              previousFocus.focus();
            }
            return;
          }
          if (event.key === "Enter" && dom.commandResults) {
            var firstResult = dom.commandResults.querySelector("[data-command-type]");
            if (firstResult) {
              event.preventDefault();
              executeCommandResult(firstResult.getAttribute("data-command-type") || "", firstResult.getAttribute("data-command-value") || "");
            }
          }
        });
      }

      if (dom.commandResults) {
        dom.commandResults.addEventListener("click", function (event) {
          var button = event.target.closest("[data-command-type]");
          if (!button) {
            return;
          }
          executeCommandResult(button.getAttribute("data-command-type") || "", button.getAttribute("data-command-value") || "");
        });
      }

      if (dom.onboardingNext) {
        dom.onboardingNext.addEventListener("click", function () {
          store.actions.advanceOnboarding();
        });
      }

      if (dom.onboardingSkip) {
        dom.onboardingSkip.addEventListener("click", function () {
          store.actions.dismissOnboarding();
        });
      }

      document.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
          event.preventDefault();
          var willOpen = !store.getState().ui.commandPaletteOpen;
          if (willOpen) {
            previousFocus = document.activeElement;
          }
          store.actions.setCommandPaletteOpen(willOpen);
          if (!willOpen && dom.commandSearch) {
            dom.commandSearch.blur();
            if (previousFocus && typeof previousFocus.focus === "function") {
              previousFocus.focus();
            }
          } else if (dom.commandSearch) {
            window.setTimeout(function () {
              dom.commandSearch.focus();
            }, 0);
          }
          return;
        }
        if (isTypingTarget(event.target)) {
          return;
        }
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
          event.preventDefault();
          persist("draft");
          return;
        }
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "g" && !event.shiftKey) {
          event.preventDefault();
          store.actions.setFeedback("Use Shift+click to build a multi-selection group, then move or style the selection together.");
          return;
        }
        if ((event.ctrlKey || event.metaKey) && event.shiftKey && event.key.toLowerCase() === "g") {
          event.preventDefault();
          var selection = store.getState().ui.selection || {};
          if (selection.sectionId) {
            store.actions.setSelection(selection.sectionId, selection.elementIndex, true);
            store.actions.setFeedback("Multi-selection group cleared.");
          }
          return;
        }
        if (event.key.toLowerCase() === "f") {
          event.preventDefault();
          store.actions.setZoom("fit");
        }
        if (event.key === "Escape") {
          store.actions.setCommandPaletteOpen(false);
          store.actions.setQuickInsertOpen(false);
          if (previousFocus && typeof previousFocus.focus === "function") {
            previousFocus.focus();
          }
        }
      });

      document.addEventListener("click", function (event) {
        if (dom.commandPalette && !event.target.closest("[data-builder-command-palette]") && !event.target.closest("[data-builder-command-search]")) {
          store.actions.setCommandPaletteOpen(false);
        }
      });
    },

    render: function render(state) {
      dom.deviceButtons.forEach(function (button) {
        var isActive = button.getAttribute("data-builder-device") === state.ui.currentDevice;
        button.classList.toggle("is-active", isActive);
        button.setAttribute("aria-selected", isActive ? "true" : "false");
      });

      if (dom.feedback) {
        dom.feedback.textContent = state.ui.feedback;
      }
      if (dom.feedbackDisplay) {
        dom.feedbackDisplay.textContent = state.ui.feedback;
      }
      if (dom.commandPalette) {
        dom.commandPalette.hidden = !state.ui.commandPaletteOpen;
        dom.commandPalette.setAttribute("aria-hidden", state.ui.commandPaletteOpen ? "false" : "true");
      }
      renderCommandResults(state);
      renderOnboarding(state);
    },
  };
}
