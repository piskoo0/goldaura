document.addEventListener("DOMContentLoaded", function () {
  const filterForm = document.querySelector(".order-filter-group");
  const tableBody = document.querySelector(".order-table tbody");
  const searchInput = filterForm.querySelector("input[name='q']");
  const statusSelect = filterForm.querySelector("select[name='status']");
  const paymentMethodSelect = filterForm.querySelector("select[name='payment_method']");
  const paymentStatusSelect = filterForm.querySelector("select[name='payment_status']");
  const dateFromInput = filterForm.querySelector("input[name='date_from']");
  const dateToInput = filterForm.querySelector("input[name='date_to']");

  let searchDebounceTimer = null;
  let activeFetchController = null;

  function getFilterParams() {
    return new URLSearchParams({
      q: searchInput.value.trim(),
      status: statusSelect.value,
      payment_method: paymentMethodSelect.value,
      payment_status: paymentStatusSelect.value,
      date_from: dateFromInput.value,
      date_to: dateToInput.value,
    });
  }

  function replaceTableBody(htmlText) {
    const parser = new DOMParser();
    const documentFragment = parser.parseFromString(htmlText, "text/html");
    const newTableBody = documentFragment.querySelector(".order-table tbody");
    if (newTableBody && tableBody) {
      tableBody.innerHTML = newTableBody.innerHTML;
    }
  }

  async function fetchFilteredOrders(updateUrl = true) {
    const params = getFilterParams();
    const queryString = params.toString();
    const url = window.location.pathname + (queryString ? `?${queryString}` : "");

    if (activeFetchController) {
      activeFetchController.abort();
    }
    activeFetchController = new AbortController();

    try {
      const response = await fetch(url, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        signal: activeFetchController.signal,
      });
      if (!response.ok) {
        return;
      }
      const htmlText = await response.text();
      replaceTableBody(htmlText);
      if (updateUrl) {
        window.history.pushState({}, "", url);
      }
    } catch (error) {
      if (error.name === "AbortError") {
        return;
      }
      console.error("Failed to fetch orders:", error);
    }
  }

  function handleSearchInput() {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(() => fetchFilteredOrders(), 300);
  }

  function handleImmediateFilterChange() {
    fetchFilteredOrders();
  }

  function applyStateFromUrl() {
    const params = new URLSearchParams(window.location.search);
    if (params.has("q")) searchInput.value = params.get("q");
    if (params.has("status")) statusSelect.value = params.get("status");
    if (params.has("payment_method")) paymentMethodSelect.value = params.get("payment_method");
    if (params.has("payment_status")) paymentStatusSelect.value = params.get("payment_status");
    if (params.has("date_from")) dateFromInput.value = params.get("date_from");
    if (params.has("date_to")) dateToInput.value = params.get("date_to");
  }

  filterForm.addEventListener("submit", function (event) {
    event.preventDefault();
    fetchFilteredOrders();
  });

  searchInput.addEventListener("input", handleSearchInput);
  statusSelect.addEventListener("change", handleImmediateFilterChange);
  paymentMethodSelect.addEventListener("change", handleImmediateFilterChange);
  paymentStatusSelect.addEventListener("change", handleImmediateFilterChange);
  dateFromInput.addEventListener("change", handleImmediateFilterChange);
  dateToInput.addEventListener("change", handleImmediateFilterChange);

  window.addEventListener("popstate", function () {
    applyStateFromUrl();
    fetchFilteredOrders(false);
  });

  applyStateFromUrl();
});
