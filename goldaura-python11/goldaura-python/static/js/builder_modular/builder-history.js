function renderHistoryStop(index, activeIndex) {
  return [
    '<button type="button" class="builder-history-stop',
    index === activeIndex ? " is-active" : "",
    '" data-builder-history-index="', index, '" aria-label="Restore state ', index + 1, '">',
    '<span></span>',
    "</button>",
  ].join("");
}

export function createHistoryModule(core) {
  var dom = core.dom;
  var store = core.store;

  function isTypingTarget(target) {
    return target && (target.closest("input, textarea, select") || target.isContentEditable);
  }

  return {
    mount: function mount() {
      if (dom.undoButton) {
        dom.undoButton.addEventListener("click", function () {
          store.actions.undo();
        });
      }
      if (dom.redoButton) {
        dom.redoButton.addEventListener("click", function () {
          store.actions.redo();
        });
      }
      if (dom.historyTimeline) {
        dom.historyTimeline.addEventListener("click", function (event) {
          var button = event.target.closest("[data-builder-history-index]");
          if (!button) {
            return;
          }
          store.actions.jumpToHistory(Number(button.getAttribute("data-builder-history-index")));
          store.actions.setFeedback("History restored.");
        });
      }
      document.addEventListener("keydown", function (event) {
        if (isTypingTarget(event.target) || !(event.ctrlKey || event.metaKey)) {
          return;
        }
        if (event.key.toLowerCase() === "z" && !event.shiftKey) {
          event.preventDefault();
          store.actions.undo();
        } else if (event.key.toLowerCase() === "y" || (event.key.toLowerCase() === "z" && event.shiftKey)) {
          event.preventDefault();
          store.actions.redo();
        }
      });
    },

    render: function render(state) {
      var history = state.ui.history;
      if (dom.undoButton) {
        dom.undoButton.disabled = history.index <= 0;
      }
      if (dom.redoButton) {
        dom.redoButton.disabled = history.index >= history.stack.length - 1;
      }
      if (dom.historyCount) {
        dom.historyCount.textContent = history.stack.length + " state" + (history.stack.length === 1 ? "" : "s");
      }
      if (dom.historyTimeline) {
        dom.historyTimeline.innerHTML = history.stack.map(function (_item, index) {
          return renderHistoryStop(index, history.index);
        }).join("");
      }
    },
  };
}
