document.addEventListener('DOMContentLoaded', function() {
  if (window.lucide) {
    window.lucide.createIcons();
  }

  const commandSearch = document.querySelector('.admin-command-search input');
  if (commandSearch) {
    document.addEventListener('keydown', function(event) {
      const isShortcut = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k';
      if (!isShortcut) {
        return;
      }
      event.preventDefault();
      commandSearch.focus();
      commandSearch.select();
    });
  }

  const userMenu = document.querySelector('.admin-user-menu');
  if (userMenu) {
    const menuButton = userMenu.querySelector('.admin-user-menu__button');
    const menuLinks = userMenu.querySelectorAll('.admin-user-menu__dropdown a');

    function closeUserMenu() {
      userMenu.classList.remove('is-open');
      if (menuButton) {
        menuButton.setAttribute('aria-expanded', 'false');
      }
    }

    function toggleUserMenu() {
      const isOpen = userMenu.classList.toggle('is-open');
      if (menuButton) {
        menuButton.setAttribute('aria-expanded', String(isOpen));
      }
    }

    if (menuButton) {
      menuButton.addEventListener('click', function(event) {
        event.stopPropagation();
        toggleUserMenu();
      });

      menuButton.addEventListener('keydown', function(event) {
        if ((event.key === 'ArrowDown' || event.key === 'Enter' || event.key === ' ') && menuLinks.length) {
          event.preventDefault();
          userMenu.classList.add('is-open');
          menuButton.setAttribute('aria-expanded', 'true');
          menuLinks[0].focus();
        }
      });
    }

    menuLinks.forEach(function(link, index) {
      link.addEventListener('keydown', function(event) {
        if (event.key === 'ArrowDown') {
          event.preventDefault();
          menuLinks[(index + 1) % menuLinks.length].focus();
        }
        if (event.key === 'ArrowUp') {
          event.preventDefault();
          menuLinks[(index - 1 + menuLinks.length) % menuLinks.length].focus();
        }
      });
    });

    document.addEventListener('click', function(event) {
      if (!userMenu.contains(event.target)) {
        closeUserMenu();
      }
    });

    document.addEventListener('keydown', function(event) {
      if (event.key === 'Escape') {
        closeUserMenu();
      }
    });
  }

  // Accordion: only one expanded at a time
  document.querySelectorAll('.accordion').forEach(function(accordion){
    accordion.querySelectorAll('.accordion-header').forEach(function(header){
      header.setAttribute('tabindex', '0');
      header.setAttribute('role', 'button');
      header.setAttribute('aria-expanded', String(header.closest('.accordion-item')?.classList.contains('expanded') || false));

      function toggleAccordion() {
        const item = header.closest('.accordion-item');
        if (!item) return;
        const expanded = item.classList.contains('expanded');
        accordion.querySelectorAll('.accordion-item.expanded').forEach(function(i){
          if(i !== item) {
            i.classList.remove('expanded');
            const otherHeader = i.querySelector('.accordion-header');
            if (otherHeader) otherHeader.setAttribute('aria-expanded', 'false');
          }
        });
        item.classList.toggle('expanded', !expanded);
        header.setAttribute('aria-expanded', String(!expanded));
      }

      header.addEventListener('click', function(){
        toggleAccordion();
      });

      header.addEventListener('keydown', function(event) {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          toggleAccordion();
        }
      });
    });
  });

  // small UX: animate cards into view
  document.querySelectorAll('.admin-content .admin-page > *').forEach(function(el, idx){
    el.style.animation = 'fadeIn .28s ease var(--delay, 0ms) both';
    el.style.setProperty('--delay', (idx*35)+'ms');
  });
});
