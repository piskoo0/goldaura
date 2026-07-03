document.addEventListener("DOMContentLoaded", function () {
  function getFormFields(form) {
    var fields = Array.from(form.querySelectorAll("[name]"));
    if (form.id) {
      Array.from(document.querySelectorAll('[form="' + form.id + '"][name]')).forEach(function (field) {
        if (!fields.includes(field)) fields.push(field);
      });
    }
    return fields;
  }

  function readFormValues(form) {
    var data = {};
    getFormFields(form).forEach(function (field) {
      if (field.type === "radio" || field.type === "checkbox") {
        if (field.checked) data[field.name] = field.value;
      } else {
        data[field.name] = field.value;
      }
    });
    return data;
  }

  function updateDraftStatus(form, state, message) {
    var status = form.querySelector("[data-draft-status]");
    if (!status) {
      var row = form.closest("tr");
      if (row) {
        status = row.querySelector("[data-draft-status]");
      }
    }
    if (!status) return;
    status.classList.remove("draft-saved", "draft-dirty", "draft-none", "draft-saving", "draft-error");
    switch (state) {
      case "saving":
        status.textContent = message || "Enregistrement...";
        status.classList.add("draft-saving");
        break;
      case "saved":
        status.textContent = message || "Brouillon enregistré";
        status.classList.add("draft-saved");
        break;
      case "dirty":
        status.textContent = message || "Modifications non enregistrées";
        status.classList.add("draft-dirty");
        break;
      case "error":
        status.textContent = message || "Erreur d'enregistrement";
        status.classList.add("draft-error");
        break;
      default:
        status.textContent = message || "Aucun brouillon";
        status.classList.add("draft-none");
        break;
    }
  }

  function sendDraft(form) {
    var saveUrl = form.dataset.draftSaveUrl;
    if (!saveUrl) return;
    updateDraftStatus(form, "saving");
    var payload = readFormValues(form);
    fetch(saveUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Requested-With": "XMLHttpRequest",
      },
      body: JSON.stringify(payload),
      credentials: "same-origin",
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().then(function (data) {
            throw new Error((data && data.message) || "Erreur d'enregistrement.");
          }).catch(function () {
            throw new Error("Erreur d'enregistrement.");
          });
        }
        return response.json();
      })
      .then(function (data) {
        if (data && data.draft_id) {
          var draftField = form.querySelector("[name='draft_id']");
          if (draftField) {
            draftField.value = data.draft_id;
          } else {
            draftField = document.createElement("input");
            draftField.type = "hidden";
            draftField.name = "draft_id";
            draftField.value = data.draft_id;
            form.appendChild(draftField);
          }
        }
        updateDraftStatus(form, "saved", data.message || "Brouillon enregistré");
        form.dataset.draftSaved = "true";
        delete form.dataset.draftDirty;
      })
      .catch(function (error) {
        updateDraftStatus(form, "error", error.message || "Erreur d'enregistrement");
      });
  }

  var debouncedSaveByForm = new WeakMap();

  function debounce(fn, delay) {
    var timer = null;
    return function () {
      var context = this;
      var args = arguments;
      clearTimeout(timer);
      timer = setTimeout(function () {
        fn.apply(context, args);
      }, delay);
    };
  }

  function getDebouncedSave(form) {
    if (!debouncedSaveByForm.has(form)) {
      debouncedSaveByForm.set(form, debounce(function () {
        sendDraft(form);
      }, 1000));
    }
    return debouncedSaveByForm.get(form);
  }

  function getDraftActionForm(button) {
    if (button.form) return button.form;
    var formId = button.getAttribute("form");
    if (formId) return document.getElementById(formId);
    return button.closest("form");
  }

  function getEditableDraftFields(form) {
    return getFormFields(form).filter(function (field) {
      return ["city", "fee", "shipping_city_id", "postal_code"].includes(field.name);
    });
  }

  function updateDraftDeletedState(button, shouldDelete) {
    var form = getDraftActionForm(button);
    if (!form) return;
    var deletedField = form.querySelector("[data-deleted-field]");
    if (!deletedField) return;

    deletedField.value = shouldDelete ? "1" : "0";
    getEditableDraftFields(form).forEach(function (input) {
      input.disabled = shouldDelete;
    });
    updateDraftStatus(form, "dirty");
    getDebouncedSave(form)();
  }

  document.querySelectorAll("form[data-draft-save-url]").forEach(function (form) {
    var debouncedSave = getDebouncedSave(form);

    var initialSaved = form.dataset.draftSaved === "true";
    updateDraftStatus(form, initialSaved ? "saved" : "none");

    getFormFields(form).forEach(function (field) {
      var markDirty = function () {
        updateDraftStatus(form, "dirty");
        form.dataset.draftDirty = "true";
        delete form.dataset.draftSaved;
        debouncedSave();
      };
      field.addEventListener("input", markDirty);
      field.addEventListener("change", markDirty);
    });

  });

  document.addEventListener("click", function (event) {
    var deleteButton = event.target.closest("[data-delete-draft]");
    if (deleteButton) {
      event.preventDefault();
      updateDraftDeletedState(deleteButton, true);
      return;
    }

    var restoreButton = event.target.closest("[data-restore-draft]");
    if (restoreButton) {
      event.preventDefault();
      updateDraftDeletedState(restoreButton, false);
    }
  });

  document.querySelectorAll("form[data-draft-key]").forEach(function (form) {
    function getDraftKey() {
      return form.dataset.draftKey;
    }

    function restoreDraft() {
      var raw = localStorage.getItem(getDraftKey());
      if (!raw) return;
      try {
        var draftData = JSON.parse(raw);
        getFormFields(form).forEach(function (field) {
          if (!(field.name in draftData)) return;
          if (field.type === "radio" || field.type === "checkbox") {
            field.checked = field.value === draftData[field.name];
          } else {
            field.value = draftData[field.name];
          }
        });
        updateDraftStatus(form, "saved", "Brouillon local présent");
      } catch (e) {
        localStorage.removeItem(getDraftKey());
      }
    }

    function clearDraft() {
      localStorage.removeItem(getDraftKey());
      updateDraftStatus(form, "none");
    }

    restoreDraft();

    form.addEventListener("input", function () {
      if (!getDraftKey()) return;
      updateDraftStatus(form, "dirty");
    });

    var saveButton = form.querySelector("[data-save-draft]");
    if (saveButton) {
      saveButton.addEventListener("click", function (event) {
        event.preventDefault();
        if (!getDraftKey()) return;
        localStorage.setItem(getDraftKey(), JSON.stringify(readFormValues(form)));
        updateDraftStatus(form, "saved", "Brouillon enregistré");
      });
    }

    var cancelButton = form.querySelector("[data-cancel-draft]");
    if (cancelButton) {
      cancelButton.addEventListener("click", function (event) {
        event.preventDefault();
        clearDraft();
      });
    }

    form.addEventListener("submit", function () {
      clearDraft();
    });
  });
});
