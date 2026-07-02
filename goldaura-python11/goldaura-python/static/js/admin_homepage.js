document.addEventListener('DOMContentLoaded', function () {
  const apiPath = '/admin/homepage/action';
  async function postAction(payload) {
    const res = await fetch(apiPath, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return res.json();
  }

  document.querySelectorAll('.homepage-available-product').forEach(function (item) {
    const checkbox = item.querySelector('.homepage-available-product__checkbox');
    if (!checkbox) return;

    item.addEventListener('click', function (event) {
      if (event.target.matches('input') || event.target.closest('input')) {
        return;
      }
      checkbox.checked = !checkbox.checked;
      checkbox.dispatchEvent(new Event('change', { bubbles: true }));
    });

    checkbox.addEventListener('change', function () {
      const section = item.closest('.homepage-section');
      const selectedList = section.querySelector('.homepage-selected-list');
      const sectionId = section.dataset.sectionId;
      if (checkbox.checked) {
        const productId = item.dataset.productId;
        const productName = item.dataset.productName;
        const productCategory = item.dataset.productCategory;
        const productImage = item.dataset.productImage;

        const card = document.createElement('article');
        card.className = 'product-item homepage-selected-product';
        card.draggable = true;
        card.dataset.productId = productId;
        card.innerHTML = `
          <div class="product-item__image"><img src="${productImage}" alt="${productName}"></div>
          <div class="product-item__info">
            <div class="product-item__top">
              <h3>${productName}</h3>
              <span class="badge-category">${productCategory}</span>
            </div>
          </div>
          <div class="product-item__actions">
            <div class="homepage-selected-product__drag" aria-hidden="true">≡</div>
            <button type="button" class="btn btn-link homepage-selected-product__remove">Retirer</button>
            <input type="hidden" name="products_${sectionId}[]" value="${productId}">
          </div>
        `;
        selectedList.appendChild(card);
        initializeSelectedProduct(card);
        // Persist immediately
        postAction({ action: 'add_product', section_id: sectionId, product_id: productId }).catch(console.error);
      } else {
        const selectedCard = section.querySelector(`.homepage-selected-product[data-product-id="${item.dataset.productId}"]`);
        if (selectedCard) {
          // Persist removal
          postAction({ action: 'remove_product', section_id: sectionId, product_id: item.dataset.productId }).catch(console.error);
          selectedCard.remove();
        }
      }
    });
  });

  function initializeSelectedProduct(card) {
    card.addEventListener('dragstart', handleDragStart);
    card.addEventListener('dragend', handleDragEnd);
    const removeButton = card.querySelector('.homepage-selected-product__remove');
    if (removeButton) {
      removeButton.addEventListener('click', function () {
        const section = card.closest('.homepage-section');
        const availableItem = section.querySelector(`.homepage-available-product[data-product-id="${card.dataset.productId}"]`);
        if (availableItem) {
          const checkbox = availableItem.querySelector('.homepage-available-product__checkbox');
          if (checkbox) checkbox.checked = false;
        }
        card.remove();
      });
    }
  }

  function handleDragStart(event) {
    event.currentTarget.classList.add('dragging');
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', event.currentTarget.dataset.productId);
  }

  function handleDragEnd(event) {
    event.currentTarget.classList.remove('dragging');
  }

  document.querySelectorAll('.homepage-selected-list').forEach(function (list) {
    list.addEventListener('dragover', function (event) {
      event.preventDefault();
      list.classList.add('drag-over');
      const afterElement = getDragAfterElement(list, event.clientY);
      const dragging = document.querySelector('.homepage-selected-product.dragging');
      if (!dragging) return;
      if (afterElement == null) {
        list.appendChild(dragging);
      } else {
        list.insertBefore(dragging, afterElement);
      }
    });

    list.addEventListener('dragleave', function () {
      list.classList.remove('drag-over');
    });

    list.addEventListener('drop', function () {
      list.classList.remove('drag-over');
      // After drop, persist new order
      const section = list.closest('.homepage-section');
      const sectionId = section.dataset.sectionId;
      const ids = [...list.querySelectorAll('.homepage-selected-product')].map(el => el.dataset.productId);
      postAction({ action: 'reorder', section_id: sectionId, product_ids: ids }).catch(console.error);
    });
  });

  function getDragAfterElement(container, y) {
    const draggableElements = [...container.querySelectorAll('.homepage-selected-product:not(.dragging)')];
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

  document.querySelectorAll('.homepage-selected-list').forEach(function (list) {
    list.querySelectorAll('.homepage-selected-product').forEach(initializeSelectedProduct);
  });

  document.querySelectorAll('.homepage-section').forEach(function (section) {
    const searchInput = section.querySelector('.homepage-search');
    const availableList = section.querySelector('.homepage-available-list');
    if (!searchInput || !availableList) return;

    searchInput.addEventListener('input', function () {
      const query = searchInput.value.trim().toLowerCase();
      availableList.querySelectorAll('.homepage-available-product').forEach(function (item) {
        const name = item.dataset.productName.toLowerCase();
        const category = item.dataset.productCategory.toLowerCase();
        const visible = !query || name.includes(query) || category.includes(query);
        item.style.display = visible ? '' : 'none';
      });
    });
  });

  // Section add / edit / delete modal handling (guard for missing elements)
  const modalEl = document.getElementById('sectionModal');
  const sectionModal = modalEl ? new bootstrap.Modal(modalEl) : null;
  const sectionForm = document.getElementById('sectionForm');
  const btnAdd = document.getElementById('btnAddSection');
  if (btnAdd) {
    btnAdd.addEventListener('click', function () {
    document.getElementById('sectionModalLabel').textContent = 'Ajouter une section';
    document.getElementById('section_id').value = '';
    document.getElementById('section_title').value = '';
    document.getElementById('section_subtitle').value = '';
    document.getElementById('section_sort_order').value = '0';
    document.getElementById('section_max_products').value = '0';
      if (sectionModal) sectionModal.show();
  });
  }

  document.querySelectorAll('.btn-edit-section').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const section = btn.closest('.homepage-section');
      if (!section) return;
      document.getElementById('sectionModalLabel').textContent = 'Modifier la section';
      document.getElementById('section_id').value = section.dataset.sectionId || '';
      document.getElementById('section_title').value = section.dataset.title || '';
      document.getElementById('section_subtitle').value = section.dataset.subtitle || '';
      document.getElementById('section_sort_order').value = section.dataset.sortOrder || '0';
      document.getElementById('section_max_products').value = section.dataset.maxProducts || '0';
      if (sectionModal) sectionModal.show();
    });
  });

  if (sectionForm) {
    sectionForm.addEventListener('submit', function (e) {
    e.preventDefault();
    const id = document.getElementById('section_id').value;
    const payload = {
      action: id ? 'edit_section' : 'create_section',
      section_id: id || undefined,
      title: document.getElementById('section_title').value,
      subtitle: document.getElementById('section_subtitle').value,
      sort_order: parseInt(document.getElementById('section_sort_order').value || 0, 10),
      max_products: parseInt(document.getElementById('section_max_products').value || 0, 10),
    };
    postAction(payload).then(r => {
      if (r.ok) window.location.reload(); else alert('Erreur: ' + (r.error || '')); 
    }).catch(err => { console.error(err); alert('Erreur'); });
  });
      }

  // Delete section
  document.querySelectorAll('.btn-delete-section').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!confirm('Supprimer cette section ?')) return;
      const section = btn.closest('.homepage-section');
      if (!section) return;
      const sectionId = section.dataset.sectionId;
      postAction({ action: 'delete_section', section_id: sectionId }).then(r => {
        if (r.ok) window.location.reload(); else alert('Erreur: ' + (r.error || ''));
      }).catch(err => { console.error(err); alert('Erreur'); });
    });
  });

  // Safety: if modal elements are missing, enable fallbacks via navigation (optional)
});
