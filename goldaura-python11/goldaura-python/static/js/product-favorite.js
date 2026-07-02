document.addEventListener('DOMContentLoaded', function () {
  const storageKey = 'guest_favorites';
  const favoritePage = window.location.pathname.startsWith('/favoris');

  function readGuestFavorites() {
    try {
      const stored = window.localStorage.getItem(storageKey);
      const parsed = stored ? JSON.parse(stored) : [];
      return Array.isArray(parsed) ? parsed.map(String) : [];
    } catch (error) {
      console.warn('Unable to read guest favorites.', error);
      return [];
    }
  }

  function writeGuestFavorites(favorites) {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(favorites));
    } catch (error) {
      console.warn('Unable to persist guest favorites.', error);
    }
  }

  function isGuestFavorite(productId) {
    return readGuestFavorites().includes(String(productId));
  }

  function setGuestFavorite(productId, favorite) {
    const productIdValue = String(productId);
    const favorites = readGuestFavorites().filter((id) => id !== productIdValue);
    if (favorite) favorites.push(productIdValue);
    writeGuestFavorites(favorites);
  }

  function setButtonState(button, favorite) {
    button.classList.toggle('active', favorite);
    button.setAttribute('aria-pressed', favorite ? 'true' : 'false');
    button.setAttribute('aria-label', favorite ? 'Retirer des favoris' : 'Ajouter aux favoris');
    button.dataset.favoriteActive = favorite ? 'true' : 'false';

    const icon = button.querySelector('.favorite-icon');
    if (icon) {
      icon.classList.toggle('bi-heart', !favorite);
      icon.classList.toggle('bi-heart-fill', favorite);
    }

    const label = button.querySelector('.favorite-label');
    if (label) {
      label.textContent = favorite ? 'Retirer des favoris' : 'Ajouter aux favoris';
    }
  }

  function pulseHeart(button) {
    button.classList.add('heart-pulse');
    window.setTimeout(() => button.classList.remove('heart-pulse'), 250);
  }

  function syncButtons(productId, favorite) {
    document.querySelectorAll(`[data-favorite-button][data-product-id="${productId}"]`).forEach((button) => {
      setButtonState(button, favorite);
      pulseHeart(button);
    });
  }

  function updateEmptyFavoritesState() {
    if (!favoritePage) return;
    const grid = document.querySelector('[data-favorites-grid]');
    const emptyState = document.querySelector('[data-favorites-empty]');
    if (!grid || !emptyState) return;

    const hasCards = grid.querySelector('[data-favorite-card]') !== null;
    emptyState.hidden = hasCards;
  }

  function removeFavoriteCard(button) {
    if (!favoritePage) return;
    const card = button.closest('[data-favorite-card]');
    if (!card) return;
    card.remove();
    updateEmptyFavoritesState();
  }

  async function toggleAuthenticatedFavorite(button) {
    const url = button.dataset.favoriteUrl;
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
      },
      credentials: 'same-origin',
    });

    if (response.redirected) {
      window.location.href = response.url;
      return null;
    }

    if (!response.ok) {
      const message = response.status === 401 || response.status === 403
        ? 'Veuillez vous connecter pour ajouter ce produit à vos favoris.'
        : 'Une erreur est survenue, veuillez réessayer.';
      throw new Error(message);
    }

    const data = await response.json();
    if (!data || !data.success) {
      throw new Error(data && data.message ? data.message : 'Une erreur est survenue, veuillez réessayer.');
    }

    return data.favorite;
  }

  async function handleFavoriteClick(button) {
    if (button.disabled) return;

    const productId = button.dataset.productId;
    const isAuthenticated = button.dataset.authenticated === 'true';
    button.disabled = true;
    button.classList.add('loading');

    try {
      let favorite;

      if (isAuthenticated) {
        favorite = await toggleAuthenticatedFavorite(button);
        if (favorite === null) return;
      } else {
        favorite = !isGuestFavorite(productId);
        setGuestFavorite(productId, favorite);
      }

      syncButtons(productId, favorite);
      if (!favorite) {
        removeFavoriteCard(button);
      }
    } catch (error) {
      console.error(error);
      alert(error.message || 'Impossible de mettre à jour les favoris. Veuillez vérifier votre connexion.');
    } finally {
      button.disabled = false;
      button.classList.remove('loading');
    }
  }

  function initializeFavoriteButton(button) {
    if (!button || button.dataset.favoriteBound === 'true') return;
    button.dataset.favoriteBound = 'true';

    if (button.dataset.authenticated !== 'true') {
      setButtonState(button, isGuestFavorite(button.dataset.productId));
    } else if (button.dataset.favoriteActive) {
      setButtonState(button, button.dataset.favoriteActive === 'true');
    }

    button.addEventListener('click', function (event) {
      event.preventDefault();
      event.stopPropagation();
      handleFavoriteClick(button);
    });
  }

  function initializeFavoriteButtons(root = document) {
    root.querySelectorAll('[data-favorite-button]').forEach(initializeFavoriteButton);
  }

  initializeFavoriteButtons();
  updateEmptyFavoritesState();

  document.addEventListener('favorites:refresh', function (event) {
    initializeFavoriteButtons(event.detail && event.detail.root ? event.detail.root : document);
  });
});
