document.addEventListener('DOMContentLoaded', function () {
  const sliders = document.querySelectorAll('.home-products-slider');

  sliders.forEach((slider) => {
    const prevEl = slider.querySelector('.swiper-button-prev');
    const nextEl = slider.querySelector('.swiper-button-next');
    const paginationEl = slider.querySelector('.swiper-pagination');
    const slides = slider.querySelectorAll('.swiper-slide');

    if (slides.length <= 5) {
      slider.classList.add('no-swiper');
      prevEl?.remove();
      nextEl?.remove();
      paginationEl?.remove();
      return;
    }

    const swiper = new Swiper(slider, {
      slidesPerView: 5,
      spaceBetween: 20,
      grabCursor: true,
      watchOverflow: true,
      navigation: {
        nextEl,
        prevEl,
      },
      pagination: {
        el: paginationEl,
        clickable: true,
      },
      breakpoints: {
        0: {
          slidesPerView: 2,
        },
        768: {
          slidesPerView: 3,
        },
        1200: {
          slidesPerView: 5,
        },
      },
    });

    setTimeout(() => {
      swiper.update();
    }, 100);
  });
});

