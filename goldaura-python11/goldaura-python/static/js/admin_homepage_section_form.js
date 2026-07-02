document.addEventListener('DOMContentLoaded', function () {
  const selectedProductsList = document.getElementById('selectedProductsList');
  const availableProductsList = document.getElementById('availableProductsList');
  const productSearch = document.getElementById('productSearch');
  const categorySelect = document.getElementById('categorySelect');
  const availableEmptyState = document.getElementById('availableEmptyState');

  if (!selectedProductsList || !availableProductsList || !categorySelect) {
    return;
  }

  let previousCategory = categorySelect.value;

  function updateSelectedCount() {
    const count = selectedProductsList.querySelectorAll('.selected-product').length;
    const selectedCount = document.getElementById('selectedCount');
    if (selectedCount) {
      selectedCount.textContent = `${count} sélectionné${count > 1 ? 's' : ''}`;
    }
  }

  function preserveScroll(fn) {
    const availScroll = availableProductsList.scrollTop;
    const selScroll = selectedProductsList.scrollTop;
    try { fn(); } catch (e) { console.error(e); }
    availableProductsList.scrollTop = availScroll;
    selectedProductsList.scrollTop = selScroll;
  }

  function updateEmptyState() {
    const visibleItems = [...availableProductsList.querySelectorAll('.available-product')].filter(row => !row.classList.contains('d-none'));
    const categoryId = categorySelect.value;
    const query = productSearch ? productSearch.value.trim().toLowerCase() : '';
    if (!categoryId) {
      availableEmptyState.textContent = 'Sélectionnez une catégorie pour afficher les produits.';
      availableEmptyState.style.display = 'block';
    } else if (visibleItems.length === 0) {
      const matchingCategoryRows = [...availableProductsList.querySelectorAll('.available-product')].filter(row => row.dataset.productCategoryId === categoryId && !row.classList.contains('d-none'));
      if (query && matchingCategoryRows.length === 0) {
        availableEmptyState.textContent = 'Aucun produit correspondant à la recherche.';
      } else {
        availableEmptyState.textContent = 'Aucun produit disponible pour cette catégorie.';
      }
      availableEmptyState.style.display = 'block';
    } else {
      availableEmptyState.style.display = 'none';
    }
  }

  function dedupeLists() {
    const selectedIds = new Set();
    selectedProductsList.querySelectorAll('.selected-product').forEach(card => {
      const productId = card.dataset.productId;
      if (!productId || selectedIds.has(productId)) {
        card.remove();
      } else {
        selectedIds.add(productId);
      }
    });

    const availableSeen = new Set();
    availableProductsList.querySelectorAll('.available-product').forEach(row => {
      const productId = row.dataset.productId;
      if (!productId || availableSeen.has(productId) || selectedIds.has(productId)) {
        row.remove();
      } else {
        availableSeen.add(productId);
      }
    });
  }

  function createAvailableProductRow({ productId, title, category, price, img, categoryId }) {
    const row = document.createElement('article');
    row.className = 'homepage-available-product available-product';
    row.dataset.productId = productId;
    row.dataset.productName = title;
    row.dataset.productCategoryId = categoryId;
    row.dataset.productCategory = category;
    row.innerHTML = `
      <div class="homepage-product-thumb"><img src="${img}" alt="${title}"></div>
      <div class="homepage-product-meta">
        <div class="homepage-product-name">${title}</div>
        <div class="homepage-product-category">${category}</div>
        <div class="product-item__meta"><span>${price}</span></div>
      </div>
      <button type="button" class="btn btn-primary btn-sm add-product">Ajouter</button>
    `;
    const button = row.querySelector('.add-product');
    button.addEventListener('click', function () {
      // safeguard: disable if already selected
      if (button.disabled) return;
      addProduct(row);
      updateEmptyState();
    });
    availableProductsList.appendChild(row);
    return row;
  }

  function removeSelectedProduct(card, showAvailable = true) {
    const productId = card.dataset.productId;
    const productRow = availableProductsList.querySelector(`.available-product[data-product-id="${productId}"]`);
    const title = card.dataset.productName || card.querySelector('.homepage-product-name')?.textContent.trim() || '';
    const category = card.dataset.productCategory || card.querySelector('.homepage-product-category')?.textContent.trim() || '';
    const categoryId = card.dataset.productCategoryId || '';
    const price = card.querySelector('.product-item__meta span')?.textContent.trim() || '';
    const img = card.querySelector('img')?.src || '';

    // animate out then remove
    card.classList.add('anim-exit');
    card.addEventListener('transitionend', function te() {
      card.removeEventListener('transitionend', te);
      card.remove();
      preserveScroll(function () {
        if (showAvailable) {
          if (productRow) {
            productRow.classList.remove('d-none');
          } else {
            createAvailableProductRow({ productId, title, category, price, img, categoryId });
          }
        }
        updateSelectedCount();
        filterAvailableProducts();
        updateEmptyState();
        updateAvailableButtonsState();
      });
    });
  }

  function initializeSelectedProduct(card) {
    card.addEventListener('dragstart', handleDragStart);
    card.addEventListener('dragend', handleDragEnd);
    const removeButton = card.querySelector('.remove-selected');
    if (removeButton) {
      removeButton.addEventListener('click', function () {
        removeSelectedProduct(card);
      });
    }
  }

  function handleDragStart(event) {
    event.currentTarget.classList.add('dragging');
  }

  function handleDragEnd(event) {
    event.currentTarget.classList.remove('dragging');
  }

  function getDragAfterElement(container, y) {
    const draggableElements = [...container.querySelectorAll('.selected-product:not(.dragging)')];
    return draggableElements.reduce((closest, child) => {
      const box = child.getBoundingClientRect();
      const offset = y - box.top - box.height / 2;
      if (offset < 0 && offset > closest.offset) {
        return { offset: offset, element: child };
      } else {
        return closest;
      }
    }, { offset: Number.NEGATIVE_INFINITY }).element;
  }

  function getImageUrl(imageValue) {
    if (!imageValue) return '';
    if (imageValue.startsWith('http://') || imageValue.startsWith('https://') || imageValue.startsWith('/')) {
      return imageValue;
    }
    return `/static/${imageValue.replace(/^\/*/, '')}`;
  }

  function renderAvailableProducts(products) {
    availableProductsList.innerHTML = '';
    if (!products.length) {
      updateEmptyState();
      return;
    }
    products.forEach(product => {
      createAvailableProductRow({
        productId: String(product.id),
        title: product.name,
        category: product.category_name,
        price: product.price,
        img: getImageUrl(product.image),
        categoryId: String(product.category_id || ''),
      });
    });
    updateAvailableButtonsState();
    updateEmptyState();
  }

  async function fetchAvailableProducts() {
    const categoryId = categorySelect.value;
    const query = productSearch ? productSearch.value.trim() : '';
    if (!categoryId) {
      availableProductsList.innerHTML = '';
      updateEmptyState();
      return;
    }

    const selectedIds = [...selectedProductsList.querySelectorAll('.selected-product')].map(c => c.dataset.productId);
    const excludeIds = selectedIds.length ? selectedIds.join(',') : '';
    availableEmptyState.textContent = 'Chargement des produits…';
    availableEmptyState.style.display = 'block';

    try {
      const url = new URL('/admin/homepage/section/products', window.location.origin);
      url.searchParams.set('category_id', categoryId);
      if (query) url.searchParams.set('q', query);
      if (excludeIds) url.searchParams.set('exclude_ids', excludeIds);
      const response = await fetch(url.toString(), { credentials: 'same-origin' });
      if (!response.ok) throw new Error('Erreur de chargement des produits');
      const data = await response.json();
      renderAvailableProducts(data.products || []);
    } catch (error) {
      console.error(error);
      availableProductsList.innerHTML = '';
      availableEmptyState.textContent = 'Impossible de charger les produits pour le moment.';
      availableEmptyState.style.display = 'block';
    }
  }

  function filterAvailableProducts() {
    fetchAvailableProducts();
  }

  function addProduct(row) {
    const productId = row.dataset.productId;
    if (selectedProductsList.querySelector(`.selected-product[data-product-id="${productId}"]`)) {
      return;
    }
    const title = row.dataset.productName;
    const category = row.dataset.productCategory;
    const price = row.querySelector('.product-item__meta span')?.textContent.trim() || row.querySelector('.homepage-product-meta .product-item__meta span')?.textContent.trim() || '';
    const img = row.querySelector('img')?.src || '';
    const categoryId = row.dataset.productCategoryId || '';

    // hide available row instead of removing so it can be restored
    // preserve scroll before DOM changes
    preserveScroll(function () {
      row.classList.add('d-none');
      const addBtn = row.querySelector('.add-product');
      if (addBtn) { addBtn.disabled = true; }

      const card = document.createElement('article');
      card.className = 'homepage-selected-product selected-product anim-enter';
      card.draggable = true;
      card.dataset.productId = productId;
      card.dataset.productCategoryId = categoryId;
      card.dataset.productCategory = category;
      card.dataset.productName = title;
      card.innerHTML = `
      <div class="homepage-product-thumb"><img src="${img}" alt="${title}"></div>
      <div class="homepage-product-meta">
        <div class="homepage-product-name">${title}</div>
        <div class="homepage-product-category">${category}</div>
        <div class="product-item__meta"><span>${price}</span></div>
      </div>
      <div class="d-flex flex-column align-items-end gap-2">
        <span class="homepage-selected-product__drag" aria-hidden="true">☰</span>
        <button type="button" class="homepage-selected-product__remove btn btn-link btn-sm text-danger remove-selected">Retirer</button>
        <input type="hidden" name="product_ids[]" value="${productId}">
      </div>
      `;
      selectedProductsList.appendChild(card);
      // force reflow then remove enter class to animate
      requestAnimationFrame(() => { card.classList.remove('anim-enter'); });
      // small success pulse
      card.classList.add('success-pulse');
      setTimeout(() => card.classList.remove('success-pulse'), 600);
      initializeSelectedProduct(card);
      updateSelectedCount();
      filterAvailableProducts();
      updateEmptyState();
      updateAvailableButtonsState();
    });
  }

  function updateAvailableButtonsState() {
    const selectedIds = new Set([...selectedProductsList.querySelectorAll('.selected-product')].map(c => c.dataset.productId));
    availableProductsList.querySelectorAll('.available-product').forEach(row => {
      const btn = row.querySelector('.add-product');
      const pid = row.dataset.productId;
      if (btn) btn.disabled = selectedIds.has(pid);
      row.classList.toggle('d-none', selectedIds.has(pid) || row.classList.contains('d-none') && row.classList.contains('forced-hidden'));
    });
  }

  function removeInvalidSelectedProducts() {
    const categoryId = categorySelect.value || '';
    if (!categoryId) return;
    const invalidCards = [...selectedProductsList.querySelectorAll('.selected-product')].filter(card => card.dataset.productCategoryId !== categoryId);
    invalidCards.forEach(card => {
      const productId = card.dataset.productId;
      const row = availableProductsList.querySelector(`.available-product[data-product-id="${productId}"]`);
      card.remove();
      if (row) {
        row.classList.remove('d-none');
        const btn = row.querySelector('.add-product');
        if (btn) btn.disabled = false;
      }
    });
  }

  selectedProductsList.addEventListener('dragover', function (event) {
    event.preventDefault();
    const afterElement = getDragAfterElement(selectedProductsList, event.clientY);
    const dragging = document.querySelector('.selected-product.dragging');
    if (!dragging) return;
    if (afterElement == null) {
      selectedProductsList.appendChild(dragging);
    } else {
      selectedProductsList.insertBefore(dragging, afterElement);
    }
  });

  availableProductsList.addEventListener('click', function (event) {
    const button = event.target.closest('.add-product');
    if (!button) return;
    const row = button.closest('.available-product');
    if (!row) return;
    addProduct(row);
    updateEmptyState();
  });

  function dedupeSelectedProducts() {
    const seen = new Set();
    selectedProductsList.querySelectorAll('.selected-product').forEach(card => {
      const productId = card.dataset.productId;
      if (seen.has(productId)) {
        card.remove();
      } else {
        seen.add(productId);
      }
    });
  }

  dedupeSelectedProducts();

  selectedProductsList.querySelectorAll('.selected-product').forEach(initializeSelectedProduct);
  dedupeLists();
  updateSelectedCount();
  filterAvailableProducts();
  updateAvailableButtonsState();

  if (productSearch) {
    productSearch.addEventListener('input', function () {
      filterAvailableProducts();
    });
  }

  categorySelect.addEventListener('change', function () {
    removeInvalidSelectedProducts();
    filterAvailableProducts();
    updateSelectedCount();
    updateAvailableButtonsState();
  });

  // remove incompatible selected products on initial load
  removeInvalidSelectedProducts();
  updateSelectedCount();
  updateAvailableButtonsState();
  filterAvailableProducts();
});
