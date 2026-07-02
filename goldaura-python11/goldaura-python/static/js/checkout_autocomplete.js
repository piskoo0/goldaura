document.addEventListener("DOMContentLoaded", function () {
  var cityInput = document.getElementById("city_input");
  var suggestionList = document.getElementById("city_suggestions");
  var total = Number(window.checkoutData.total || 0);
  var threshold = Number(window.checkoutData.threshold || 0);
  var defaultShipping = Number(window.checkoutData.defaultShipping || 0);
  var shippingFeeField = document.getElementById("shipping_fee_eur");
  var grandTotalEl = document.getElementById("grand_total");
  var currentShipping = Number(window.checkoutData.currentShipping || defaultShipping);
  var cityCache = {};
  var form = document.getElementById("checkout_form");
  var zipInput = form.querySelector("input[name='zip']");
  var zipErrorElement = form.querySelector(".field-error[data-field='zip']");
  var validateZipUrl = window.checkoutData.validateZipUrl;
  var shippingCalculateUrl = window.checkoutData.shippingCalculateUrl;
  var paymentMethodSelect = form.querySelector("select[name='payment_method']");
  var fieldErrors = document.querySelectorAll(".field-error[data-field]");

  function formatMoney(value) {
    var amount = Number(value) || 0;
    if (Number.isInteger(amount)) {
      return amount + " DH";
    }
    return amount.toFixed(2).replace(".", ",") + " DH";
  }

  function renderGrand(totalAmount) {
    grandTotalEl.textContent = formatMoney(totalAmount);
  }

  function setShipping(shipping) {
    var fee = Number(shipping) || 0;
    shippingFeeField.value = fee;
    renderGrand(total + fee);
  }

  function fetchShipping(cityName, paymentMethod) {
    if (!shippingCalculateUrl) {
      return Promise.resolve(null);
    }
    var url = shippingCalculateUrl + "?city=" + encodeURIComponent(cityName || "") + "&payment_method=" + encodeURIComponent(paymentMethod || "");
    return fetch(url, { credentials: "same-origin" })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Impossible de calculer la livraison.");
        }
        return response.json();
      })
      .then(function (data) {
        if (data && typeof data.shipping !== "undefined") {
          setShipping(data.shipping);
        }
        return data;
      })
      .catch(function () {
        return null;
      });
  }

  function findCityFee(cityName, results) {
    if (!cityName) {
      return null;
    }
    var normalized = cityName.trim().toLowerCase();
    if (Array.isArray(results)) {
      for (var i = 0; i < results.length; i += 1) {
        var item = results[i];
        if (String(item.city).trim().toLowerCase() === normalized) {
          return Number(item.fee_eur) || 0;
        }
      }
    }
    if (cityCache[normalized] != null) {
      return Number(cityCache[normalized]) || 0;
    }
    var items = suggestionList.querySelectorAll("li[data-city]");
    for (var j = 0; j < items.length; j += 1) {
      var li = items[j];
      if (String(li.dataset.city).trim().toLowerCase() === normalized) {
        return Number(li.dataset.fee) || 0;
      }
    }
    return null;
  }

  function clearFieldError(field) {
    var errorElement = form.querySelector(".field-error[data-field='" + field + "']");
    if (errorElement) {
      errorElement.textContent = "";
    }
  }

  function clearZipError() {
    if (zipErrorElement) {
      zipErrorElement.textContent = "";
    }
  }

  function clearAllErrors() {
    fieldErrors.forEach(function (errorElement) {
      errorElement.textContent = "";
    });
  }

  function normalizePostalCode(value) {
    var digits = String(value || "").replace(/\D/g, "");
    return digits.length === 5 ? digits : null;
  }

  function setZipError(message) {
    if (zipErrorElement) {
      zipErrorElement.textContent = message || "";
    }
  }

  function validateCityPostalCode(city, zip) {
    clearZipError();
    var normalized = normalizePostalCode(zip);
    if (!normalized) {
      if (zip) {
        setZipError("Le code postal doit contenir exactement 5 chiffres.");
        return Promise.resolve(false);
      }
      return Promise.resolve(true);
    }
    if (!city.trim()) {
      return Promise.resolve(true);
    }
    var url = validateZipUrl + "?city=" + encodeURIComponent(city.trim()) + "&zip=" + encodeURIComponent(zip);
    return fetch(url, { credentials: "same-origin" })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Network error");
        }
        return response.json();
      })
      .then(function (data) {
        if (!data.valid) {
          setZipError(data.message || "Le code postal ne correspond pas à la ville sélectionnée.");
          return false;
        }
        setZipError("");
        return true;
      })
      .catch(function () {
        return true;
      });
  }

  function validateForm() {
    clearAllErrors();
    var values = {
      full_name: form.querySelector("input[name='full_name']").value.trim(),
      phone: form.querySelector("input[name='phone']").value.trim(),
      email: form.querySelector("input[name='email']").value.trim(),
      address: form.querySelector("input[name='address']").value.trim(),
      city: form.querySelector("input[name='city']").value.trim(),
      zip: form.querySelector("input[name='zip']").value.trim(),
      country: form.querySelector("input[name='country']").value.trim(),
    };
    var errors = {};
    if (!values.full_name) {
      errors.full_name = "Le nom complet est requis.";
    }
    if (!values.phone) {
      errors.phone = "Le numéro de téléphone est requis.";
    }
    if (!values.email) {
      errors.email = "L'email est requis.";
    } else if (values.email.indexOf("@") === -1 || values.email.indexOf(".") === -1) {
      errors.email = "Adresse email invalide.";
    }
    if (!values.address) {
      errors.address = "L'adresse est requise.";
    }
    if (!values.city) {
      errors.city = "La ville est requise.";
    }
    if (!values.zip || !normalizePostalCode(values.zip)) {
      errors.zip = "Le code postal doit contenir exactement 5 chiffres.";
    }
    if (!values.country) {
      errors.country = "Le pays est requis.";
    }
    Object.keys(errors).forEach(function (field) {
      var errorElement = form.querySelector(".field-error[data-field='" + field + "']");
      if (errorElement) {
        errorElement.textContent = errors[field];
      }
    });
    return Object.keys(errors).length === 0;
  }

  function updateShipping(cityName, results) {
    if (total >= threshold) {
      setShipping(0);
      return;
    }
    var name = String(cityName || "").trim();
    var paymentMethod = paymentMethodSelect ? paymentMethodSelect.value : "";
    if (shippingCalculateUrl) {
      fetchShipping(name, paymentMethod).then(function (data) {
        if (!data) {
          if (!name) {
            setShipping(defaultShipping);
            return;
          }
          var fee = findCityFee(name, results);
          if (fee !== null) {
            setShipping(fee);
          } else {
            setShipping(defaultShipping);
          }
        }
      });
      return;
    }
    if (!name) {
      setShipping(defaultShipping);
      return;
    }
    var fee = findCityFee(name, results);
    if (fee !== null) {
      setShipping(fee);
    } else {
      setShipping(defaultShipping);
    }
  }

  function setActiveSuggestion(index) {
    var items = Array.from(suggestionList.querySelectorAll("li"));
    items.forEach(function (item, i) {
      item.classList.toggle("active", i === index);
    });
    return items[index] || null;
  }

  function clearSuggestions() {
    suggestionList.innerHTML = "";
    suggestionList.classList.remove("visible");
  }

  function showSuggestions(items) {
    suggestionList.innerHTML = "";
    cityCache = {};
    if (!items.length) {
      suggestionList.classList.remove("visible");
      return;
    }
    items.forEach(function (item) {
      var li = document.createElement("li");
      li.textContent = item.city + " — " + formatMoney(item.fee_eur);
      li.dataset.city = item.city;
      li.dataset.fee = item.fee_eur;
      cityCache[String(item.city).trim().toLowerCase()] = Number(item.fee_eur) || 0;
      li.tabIndex = 0;
      li.addEventListener("click", function () {
        cityInput.value = item.city;
        updateShipping(item.city, items);
        clearSuggestions();
      });
      li.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
          event.preventDefault();
          cityInput.value = item.city;
          updateShipping(item.city, items);
          clearSuggestions();
          cityInput.focus();
        }
      });
      suggestionList.appendChild(li);
    });
    suggestionList.classList.add("visible");
  }

  function fetchCities(query) {
    if (!query) {
      return Promise.resolve([]);
    }
    var url = window.checkoutData.searchUrl + "?q=" + encodeURIComponent(query);
    return fetch(url, { credentials: "same-origin" })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Impossible de récupérer les villes.");
        }
        return response.json();
      });
  }

  function debounce(fn, delay) {
    var timer = null;
    return function () {
      var args = arguments;
      clearTimeout(timer);
      timer = setTimeout(function () {
        fn.apply(null, args);
      }, delay);
    };
  }

  var selectedIndex = -1;

  function handleCityInput(query) {
    updateShipping(query);
    if (!query) {
      clearSuggestions();
      return;
    }
    fetchCities(query).then(function (results) {
      if (!Array.isArray(results)) {
        clearSuggestions();
        return;
      }
      showSuggestions(results);
      updateShipping(query, results);
      selectedIndex = -1;
    }).catch(function () {
      clearSuggestions();
    });
  }

  form.addEventListener("submit", function (event) {
    if (!validateForm()) {
      event.preventDefault();
      return;
    }
    event.preventDefault();
    validateCityPostalCode(cityInput.value.trim(), zipInput.value.trim()).then(function (valid) {
      if (valid) {
        form.submit();
      }
    });
  });

  cityInput.addEventListener("input", debounce(function () {
    handleCityInput(cityInput.value.trim());
  }, 250));

  cityInput.addEventListener("blur", function () {
    var value = cityInput.value.trim();
    if (value) {
      updateShipping(value);
      validateCityPostalCode(value, zipInput.value.trim());
    } else {
      updateShipping("");
    }
    setTimeout(clearSuggestions, 150);
  });

  if (paymentMethodSelect) {
    paymentMethodSelect.addEventListener("change", function () {
      updateShipping(cityInput.value.trim());
    });
  }

  if (zipInput) {
    zipInput.addEventListener("input", debounce(function () {
      validateCityPostalCode(cityInput.value.trim(), zipInput.value.trim());
    }, 250));

    zipInput.addEventListener("blur", function () {
      validateCityPostalCode(cityInput.value.trim(), zipInput.value.trim());
    });
  }

  cityInput.addEventListener("keydown", function (event) {
    var items = Array.from(suggestionList.querySelectorAll("li"));
    if (!items.length) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      selectedIndex = Math.min(selectedIndex + 1, items.length - 1);
      setActiveSuggestion(selectedIndex);
      items[selectedIndex].focus();
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      selectedIndex = Math.max(selectedIndex - 1, 0);
      setActiveSuggestion(selectedIndex);
      items[selectedIndex].focus();
    } else if (event.key === "Enter" && selectedIndex >= 0) {
      event.preventDefault();
      var selected = setActiveSuggestion(selectedIndex);
      if (selected) {
        cityInput.value = selected.dataset.city;
        updateShipping(selected.dataset.city);
        clearSuggestions();
      }
    } else if (event.key === "Escape") {
      clearSuggestions();
    }
  });

  document.addEventListener("click", function (event) {
    if (!event.target.closest(".autocomplete-wrapper")) {
      clearSuggestions();
    }
  });

  if (cityInput.value.trim()) {
    handleCityInput(cityInput.value.trim());
  } else {
    updateShipping("");
  }
});
