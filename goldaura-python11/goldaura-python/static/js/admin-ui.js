document.addEventListener('DOMContentLoaded', function() {
  if (window.lucide) {
    window.lucide.createIcons();
  }

  const userMenu = document.querySelector('.admin-user-menu');
  if (userMenu) {
    const menuButton = userMenu.querySelector('.admin-user-menu__button');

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
    }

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
      header.addEventListener('click', function(){
        const item = header.closest('.accordion-item');
        const expanded = item.classList.contains('expanded');
        // collapse all
        accordion.querySelectorAll('.accordion-item.expanded').forEach(function(i){
          if(i !== item) i.classList.remove('expanded');
        });
        // toggle clicked
        if(expanded) item.classList.remove('expanded'); else item.classList.add('expanded');
      });
    });
  });

  // small UX: animate cards into view
  document.querySelectorAll('.admin-content .admin-page > *').forEach(function(el, idx){
    el.style.animation = 'fadeIn .28s ease var(--delay, 0ms) both';
    el.style.setProperty('--delay', (idx*35)+'ms');
  });
});
