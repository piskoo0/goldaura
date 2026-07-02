document.addEventListener('DOMContentLoaded', function () {
  var toggleButton = document.querySelector('.admin-mobile-toggle');
  var sidebar = document.getElementById('admin-sidebar');
  var overlay = document.querySelector('.admin-sidebar-overlay');
  var navLinks = document.querySelectorAll('.admin-nav a, .admin-sidebar__footer a');
  var logoLinks = document.querySelectorAll('.admin-logo-link');

  if (!toggleButton || !sidebar) {
    return;
  }

  function closeSidebar() {
    sidebar.classList.remove('is-open');
    toggleButton.setAttribute('aria-expanded', 'false');
    if (overlay) {
      overlay.classList.remove('is-visible');
    }
  }

  function openSidebar() {
    sidebar.classList.add('is-open');
    toggleButton.setAttribute('aria-expanded', 'true');
    if (overlay) {
      overlay.classList.add('is-visible');
    }
  }

  toggleButton.addEventListener('click', function () {
    var isOpen = sidebar.classList.contains('is-open');
    if (isOpen) {
      closeSidebar();
    } else {
      openSidebar();
    }
  });

  if (overlay) {
    overlay.addEventListener('click', closeSidebar);
  }

  navLinks.forEach(function (link) {
    link.addEventListener('click', function () {
      if (window.innerWidth <= 980) {
        window.setTimeout(closeSidebar, 0);
      }
    });
  });

  logoLinks.forEach(function (link) {
    link.addEventListener('click', function (event) {
      if (window.innerWidth <= 980) {
        closeSidebar();
      }
    });
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
      closeSidebar();
    }
  });

  window.addEventListener('resize', function () {
    if (window.innerWidth > 980) {
      closeSidebar();
    }
  });
});
