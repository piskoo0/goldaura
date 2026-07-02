document.addEventListener('DOMContentLoaded', function () {
  const carousels = document.querySelectorAll('.section-carousel');
  carousels.forEach(function (carousel) {
    const track = carousel.querySelector('.carousel-track');
    const items = Array.from(track.children);
    const prevButton = carousel.querySelector('.carousel-arrow-left');
    const nextButton = carousel.querySelector('.carousel-arrow-right');
    const viewport = carousel.querySelector('.carousel-viewport');
    const indicatorsContainer = carousel.querySelector('.carousel-indicators');

    if (!track || !items.length || !prevButton || !nextButton || !viewport || !indicatorsContainer) {
      return;
    }

    let currentIndex = 0;
    const itemCount = items.length;
    let indicatorButtons = [];

    function getVisibleCount() {
      const width = window.innerWidth;
      if (width < 768) return 2;
      if (width < 1200) return 3;
      return 5;
    }

    function getPageCount(visibleCount) {
      return Math.max(1, Math.ceil(itemCount / visibleCount));
    }

    function updateButtons() {
      const visibleCount = getVisibleCount();
      prevButton.style.opacity = currentIndex === 0 ? '0' : '1';
      prevButton.style.pointerEvents = currentIndex === 0 ? 'none' : 'auto';
      nextButton.style.opacity = currentIndex >= itemCount - visibleCount ? '0' : '1';
      nextButton.style.pointerEvents = currentIndex >= itemCount - visibleCount ? 'none' : 'auto';
    }

    function updateIndicators() {
      const visibleCount = getVisibleCount();
      const pageCount = getPageCount(visibleCount);
      const activePage = Math.floor(currentIndex / visibleCount);

      if (indicatorButtons.length !== pageCount) {
        indicatorsContainer.innerHTML = '';
        indicatorButtons = [];

        for (let page = 0; page < pageCount; page += 1) {
          const button = document.createElement('button');
          button.type = 'button';
          button.className = 'carousel-indicator';
          button.setAttribute('aria-label', `Page ${page + 1}`);
          button.dataset.page = page;
          button.addEventListener('click', function () {
            scrollToIndex(page * getVisibleCount());
          });
          indicatorsContainer.appendChild(button);
          indicatorButtons.push(button);
        }
      }

      indicatorButtons.forEach((button, index) => {
        button.classList.toggle('active', index === activePage);
      });

      indicatorsContainer.style.display = pageCount > 1 ? 'flex' : 'none';
    }

    function scrollToIndex(index) {
      const visibleCount = getVisibleCount();
      const maxIndex = Math.max(0, itemCount - visibleCount);
      const clamped = Math.max(0, Math.min(index, maxIndex));
      currentIndex = clamped;
      const itemWidth = items[0].getBoundingClientRect().width;
      track.style.transform = `translateX(-${clamped * itemWidth}px)`;
      updateButtons();
      updateIndicators();
    }

    nextButton.addEventListener('click', function () {
      scrollToIndex(currentIndex + getVisibleCount());
    });

    prevButton.addEventListener('click', function () {
      scrollToIndex(currentIndex - getVisibleCount());
    });

    window.addEventListener('resize', function () {
      scrollToIndex(currentIndex);
    });

    track.style.transition = 'transform 0.45s ease';
    updateButtons();
    updateIndicators();
  });
});
