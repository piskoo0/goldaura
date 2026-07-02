document.addEventListener('DOMContentLoaded', function() {
  const userMenuToggle = document.getElementById('user-menu-toggle');
  const userMenuDropdown = document.getElementById('user-menu-dropdown');

  if (!userMenuToggle || !userMenuDropdown) return;

  // Toggle dropdown on avatar click
  userMenuToggle.addEventListener('click', function(e) {
    e.stopPropagation();
    userMenuDropdown.classList.toggle('active');
    userMenuToggle.setAttribute('aria-expanded', userMenuDropdown.classList.contains('active'));
  });

  // Close dropdown when clicking outside
  document.addEventListener('click', function(e) {
    if (!userMenuToggle.contains(e.target) && !userMenuDropdown.contains(e.target)) {
      userMenuDropdown.classList.remove('active');
      userMenuToggle.setAttribute('aria-expanded', 'false');
    }
  });

  // Close dropdown when clicking on a link
  const dropdownItems = userMenuDropdown.querySelectorAll('.dropdown-item');
  dropdownItems.forEach(item => {
    item.addEventListener('click', function() {
      userMenuDropdown.classList.remove('active');
      userMenuToggle.setAttribute('aria-expanded', 'false');
    });
  });

  // Close dropdown on Escape key
  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      userMenuDropdown.classList.remove('active');
      userMenuToggle.setAttribute('aria-expanded', 'false');
    }
  });
});
