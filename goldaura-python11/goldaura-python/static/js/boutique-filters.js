/**
 * Boutique Filters - Auto-filtering with real-time updates
 * Features:
 * - Automatic filter updates (category, sort, search)
 * - Debounced search (300ms delay)
 * - Loading spinner during requests
 * - Filter persistence in localStorage
 * - AJAX product grid updates
 */

document.addEventListener('DOMContentLoaded', function () {
  // Get DOM elements
  const filtersForm = document.getElementById('filters-form');
  const searchInput = document.getElementById('search-input');
  const categorySelect = document.getElementById('category-select');
  const sortSelect = document.getElementById('sort-select');
  const productsGrid = document.getElementById('products-grid');
  const loadingSpinner = document.getElementById('loading-spinner');
  const noResultsMessage = document.getElementById('no-results-message');
  const isAuthenticated = productsGrid && productsGrid.dataset.authenticated === 'true';

  // Debounce timer for search
  let searchDebounceTimer = null;

  /**
   * Show loading spinner
   */
  function showLoadingSpinner() {
    loadingSpinner.style.display = 'flex';
  }

  /**
   * Hide loading spinner
   */
  function hideLoadingSpinner() {
    loadingSpinner.style.display = 'none';
  }

  /**
   * Build product HTML card from product data
   */
  function buildProductCard(product) {
    const imageUrl = product.image_url || `/static/img/${product.image}`;
    const productUrl = `/produit/${product.slug}`;
    const activeClass = product.is_favorite ? ' active' : '';
    const favoriteIconClass = product.is_favorite ? 'bi-heart-fill' : 'bi-heart';
    const favoriteLabel = product.is_favorite ? 'Retirer des favoris' : 'Ajouter aux favoris';
    const favoritePressed = product.is_favorite ? 'true' : 'false';
    
    const oldPriceHtml = product.old_price_eur && product.old_price_eur > product.price_eur
      ? `<p class="price-old"><del>${formatMAD(product.old_price_eur)}</del></p>`
      : '';

    return `
      <article class="card product-card" data-favorite-card>
        <div class="img-product-card card-img">
          <a href="${productUrl}">
            <img src="${imageUrl}" alt="${product.name}" loading="lazy">
          </a>
          <button
            type="button"
            class="fav-btn${activeClass}"
            aria-label="${favoriteLabel}"
            aria-pressed="${favoritePressed}"
            data-favorite-button
            data-product-id="${product.id}"
            data-favorite-url="${product.favorite_url}"
            data-login-url="${product.login_url}"
            data-authenticated="${isAuthenticated ? 'true' : 'false'}"
            data-favorite-active="${favoritePressed}"
          >
            <i class="bi ${favoriteIconClass} favorite-icon" aria-hidden="true"></i>
          </button>
        </div>
        <div class="card-body">
          <h3><a href="${productUrl}">${product.name}</a></h3>
          ${oldPriceHtml}
          <p class="price">${formatMAD(product.price_eur)}</p>
          <form method="post" action="/cart/add/${product.id}">
            <button class="btn btn-gold">Ajouter</button>
          </form>
        </div>
      </article>
    `;
  }

  /**
   * Format price to MAD (simplified - adjust if needed)
   */
  function formatMAD(price) {
    return `${price} MAD`;
  }

  /**
   * Get current filter values
   */
  function getFilterValues() {
    return {
      q: searchInput.value.trim(),
      cat: categorySelect.value,
      sort: sortSelect.value
    };
  }

  /**
   * Save filters to localStorage
   */
  function saveFiltersToStorage(filters) {
    localStorage.setItem('boutique_filters', JSON.stringify(filters));
  }

  /**
   * Load filters from localStorage
   */
  function loadFiltersFromStorage() {
    const stored = localStorage.getItem('boutique_filters');
    return stored ? JSON.parse(stored) : null;
  }

  /**
   * Apply saved filters to form
   */
  function applySavedFilters() {
    const saved = loadFiltersFromStorage();
    if (saved) {
      if (saved.q) searchInput.value = saved.q;
      if (saved.cat) categorySelect.value = saved.cat;
      if (saved.sort) sortSelect.value = saved.sort;
    }
  }

  /**
   * Fetch products from API with current filters
   */
  async function fetchProducts() {
    const filters = getFilterValues();
    saveFiltersToStorage(filters);

    showLoadingSpinner();
    noResultsMessage.style.display = 'none';

    try {
      const params = new URLSearchParams(filters);
      const response = await fetch(`/api/products?${params}`, {
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      });

      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

      const data = await response.json();

      // Update grid
      if (data.products && data.products.length > 0) {
        const productsHTML = data.products.map(buildProductCard).join('');
        productsGrid.innerHTML = productsHTML;
        document.dispatchEvent(new CustomEvent('favorites:refresh', { detail: { root: productsGrid } }));
      } else {
        productsGrid.innerHTML = '';
        noResultsMessage.style.display = 'block';
      }
    } catch (error) {
      console.error('Error fetching products:', error);
      productsGrid.innerHTML = '<p class="error">Erreur lors du chargement des produits.</p>';
    } finally {
      hideLoadingSpinner();
    }
  }

  /**
   * Handle search input (with debounce)
   */
  function handleSearchInput() {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(fetchProducts, 300);
  }

  /**
   * Handle immediate filter changes (no debounce)
   */
  function handleFilterChange() {
    fetchProducts();
  }

  // Event listeners
  searchInput.addEventListener('input', handleSearchInput);
  categorySelect.addEventListener('change', handleFilterChange);
  sortSelect.addEventListener('change', handleFilterChange);

  // Initialize
  applySavedFilters();

  // Refresh products on page load if filters were saved
  const savedFilters = loadFiltersFromStorage();
  if (savedFilters && (savedFilters.q || savedFilters.cat || savedFilters.sort !== 'new')) {
    fetchProducts();
  }
});

