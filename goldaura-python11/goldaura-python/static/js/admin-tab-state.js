(function () {
  const STORAGE_PREFIX = 'goldaura-admin-tab-state';

  function getPageKey() {
    return window.location.pathname.replace(/\/$/, '') || '/';
  }

  function getSessionStorage() {
    try {
      return window.sessionStorage;
    } catch (error) {
      return null;
    }
  }

  function getStateKey(scope) {
    return `${STORAGE_PREFIX}:${scope}:${getPageKey()}`;
  }

  function readState() {
    const storage = getSessionStorage();
    if (!storage) return {};
    try {
      return JSON.parse(storage.getItem(getStateKey('state')) || '{}') || {};
    } catch (error) {
      return {};
    }
  }

  function writeState(state) {
    const storage = getSessionStorage();
    if (!storage) return;
    try {
      storage.setItem(getStateKey('state'), JSON.stringify(state));
    } catch (error) {
      // ignore storage issues
    }
  }

  function getUrlTab() {
    const params = new URLSearchParams(window.location.search);
    return params.get('tab');
  }

  function getTabCandidates() {
    return Array.from(document.querySelectorAll('.tab-btn[data-tab]'))
      .map((btn) => btn.dataset.tab)
      .filter(Boolean);
  }

  function hasTabControls() {
    return getTabCandidates().length > 0;
  }

  function getActiveTab(defaultTab = 'general') {
    const candidates = getTabCandidates();
    const fromUrl = getUrlTab();
    if (fromUrl && candidates.includes(fromUrl)) {
      return fromUrl;
    }
    const state = readState();
    if (state.tab && candidates.includes(state.tab)) {
      return state.tab;
    }
    const activeButton = document.querySelector('.tab-btn.active');
    if (activeButton?.dataset.tab) {
      return activeButton.dataset.tab;
    }
    return candidates[0] || defaultTab;
  }

  function setActiveTab(tabName, options = {}) {
    const { persist = true, updateUrl = true } = options;
    const buttons = Array.from(document.querySelectorAll('.tab-btn[data-tab]'));
    const panels = Array.from(document.querySelectorAll('.tab-panel[data-tab-panel]'));
    const resolvedTab = tabName || getActiveTab();

    buttons.forEach((button) => {
      const isActive = button.dataset.tab === resolvedTab;
      button.classList.toggle('active', isActive);
      button.setAttribute('aria-selected', isActive ? 'true' : 'false');
    });

    panels.forEach((panel) => {
      const isActive = panel.dataset.tabPanel === resolvedTab;
      panel.hidden = !isActive;
      panel.setAttribute('data-active', isActive ? 'true' : 'false');
    });

    if (persist) {
      persistState({ tab: resolvedTab });
    }

    if (updateUrl) {
      const url = new URL(window.location.href);
      if (resolvedTab) {
        url.searchParams.set('tab', resolvedTab);
      } else {
        url.searchParams.delete('tab');
      }
      const nextUrl = `${url.pathname}${url.search}${url.hash}`;
      if (window.location.pathname + window.location.search + window.location.hash !== nextUrl) {
        window.history.replaceState({}, '', nextUrl);
      }
    }
  }

  function getCollapseKey(element) {
    if (!element) return null;
    if (element.dataset.adminCollapseKey) return element.dataset.adminCollapseKey;
    const container = element.closest('.about-card, .paragraph-card, .panel-card');
    if (!container) return null;
    if (container.dataset.tabPanel) {
      return `tab:${container.dataset.tabPanel}`;
    }
    if (container.dataset.paragraphCard) {
      const siblings = Array.from(container.parentElement?.children || []);
      return `paragraph:${siblings.indexOf(container)}`;
    }
    const siblings = Array.from(container.parentElement?.children || []);
    return `panel:${siblings.indexOf(container)}`;
  }

  function persistState(extra = {}) {
    const state = readState();
    const scrollState = { x: window.scrollX, y: window.scrollY };
    const currentTab = extra.tab || getActiveTab();
    const collapsed = {};
    document.querySelectorAll('.about-card, .paragraph-card, .panel-card').forEach((card) => {
      const key = getCollapseKey(card);
      if (key) {
        collapsed[key] = card.classList.contains('collapsed');
      }
    });
    writeState({
      ...state,
      ...extra,
      tab: currentTab,
      scroll: scrollState,
      collapsed,
      focus: state.focus,
    });
  }

  function restoreState() {
    const state = readState();
    const initialTab = getUrlTab() || state.tab || getActiveTab();
    setActiveTab(initialTab, { persist: false, updateUrl: false });

    if (state.collapsed) {
      document.querySelectorAll('.about-card, .paragraph-card, .panel-card').forEach((card) => {
        const key = getCollapseKey(card);
        if (!key) return;
        const isCollapsed = state.collapsed[key];
        card.classList.toggle('collapsed', Boolean(isCollapsed));
        const toggleButton = card.querySelector('.card-toggle');
        if (toggleButton) {
          const expanded = !card.classList.contains('collapsed');
          toggleButton.setAttribute('aria-expanded', expanded ? 'true' : 'false');
          toggleButton.textContent = expanded ? (toggleButton.dataset.expandLabel || 'Collapse') : (toggleButton.dataset.collapseLabel || 'Expand');
        }
      });
    }

    if (state.scroll) {
      window.scrollTo({ left: state.scroll.x || 0, top: state.scroll.y || 0 });
    }

    if (state.focus) {
      window.setTimeout(() => {
        const target = document.querySelector(`[id="${CSS.escape(state.focus)}"]`) || document.querySelector(`[name="${CSS.escape(state.focus)}"]`);
        if (target && typeof target.focus === 'function') {
          target.focus();
        }
      }, 120);
    }
  }

  function getElementKey(element) {
    if (!element) return null;
    if (element.id) return element.id;
    if (element.name) return element.name;
    if (element.dataset.inputId) return element.dataset.inputId;
    if (element.getAttribute('data-target-input')) return element.getAttribute('data-target-input');
    return null;
  }

  function bindEvents() {
    document.querySelectorAll('.tab-btn[data-tab]').forEach((button) => {
      button.addEventListener('click', () => {
        setActiveTab(button.dataset.tab, { persist: true, updateUrl: true });
      });
    });

    document.addEventListener('click', (event) => {
      const toggleButton = event.target.closest('.card-toggle');
      if (!toggleButton) return;
      const card = toggleButton.closest('.about-card, .paragraph-card, .panel-card');
      if (!card) return;
      window.setTimeout(() => {
        persistState();
      }, 0);
    });

    document.addEventListener('focusin', (event) => {
      const key = getElementKey(event.target);
      if (!key) return;
      const state = readState();
      writeState({ ...state, focus: key });
    });

    document.addEventListener('input', () => {
      persistState();
    }, true);

    window.addEventListener('scroll', () => {
      persistState();
    }, { passive: true });

    document.addEventListener('submit', (event) => {
      const form = event.target;
      if (!(form instanceof HTMLFormElement)) return;
      if (!hasTabControls()) return;
      const activeTab = getActiveTab();
      if (!activeTab) return;

      persistState({ tab: activeTab });
      const originalAction = form.dataset.originalAction || form.getAttribute('action') || window.location.href;
      form.dataset.originalAction = originalAction;

      const actionUrl = new URL(originalAction, window.location.origin);
      actionUrl.searchParams.set('tab', activeTab);
      form.setAttribute('data-active-tab', activeTab);
      form.action = `${actionUrl.pathname}${actionUrl.search}${actionUrl.hash}`;
    }, true);
  }

  document.addEventListener('DOMContentLoaded', () => {
    bindEvents();
    restoreState();
    persistState();
  });

  window.AdminTabState = {
    persist: persistState,
    restore: restoreState,
    setActiveTab,
  };
})();
