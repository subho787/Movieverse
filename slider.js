/* ============================================
   Homepage Hero Slider
   Auto-sliding with 4 second delay
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    initHeroSlider();
});

function initHeroSlider() {
    const slider = document.querySelector('.hero-slider');
    if (!slider) return;

    const slides = slider.querySelectorAll('.hero-slide');
    const dotsContainer = document.querySelector('.hero-dots');

    if (slides.length === 0) return;

    let currentIndex = 0;
    let autoSlideTimer = null;
    const SLIDE_INTERVAL = 4000; // 4 seconds

    // Create dots
    if (dotsContainer) {
        slides.forEach((_, i) => {
            const dot = document.createElement('div');
            dot.className = `hero-dot ${i === 0 ? 'active' : ''}`;
            dot.addEventListener('click', () => goToSlide(i));
            dotsContainer.appendChild(dot);
        });
    }

    // Initialize first slide
    slides[0].classList.add('active');

    function goToSlide(index) {
        // Remove active from current
        slides[currentIndex].classList.remove('active');

        const dots = dotsContainer ? dotsContainer.querySelectorAll('.hero-dot') : [];
        if (dots[currentIndex]) dots[currentIndex].classList.remove('active');

        // Set new index
        currentIndex = index;
        if (currentIndex >= slides.length) currentIndex = 0;
        if (currentIndex < 0) currentIndex = slides.length - 1;

        // Activate new slide
        slides[currentIndex].classList.add('active');
        if (dots[currentIndex]) dots[currentIndex].classList.add('active');

        // Reset timer
        resetAutoSlide();
    }

    function nextSlide() {
        goToSlide(currentIndex + 1);
    }

    function prevSlide() {
        goToSlide(currentIndex - 1);
    }

    function resetAutoSlide() {
        if (autoSlideTimer) clearInterval(autoSlideTimer);
        autoSlideTimer = setInterval(nextSlide, SLIDE_INTERVAL);
    }

    // Start auto-slide
    resetAutoSlide();

    // Pause on hover
    slider.addEventListener('mouseenter', () => {
        if (autoSlideTimer) clearInterval(autoSlideTimer);
    });

    slider.addEventListener('mouseleave', () => {
        resetAutoSlide();
    });

    // Touch support for mobile
    let touchStartX = 0;
    let touchEndX = 0;

    slider.addEventListener('touchstart', (e) => {
        touchStartX = e.changedTouches[0].screenX;
    }, { passive: true });

    slider.addEventListener('touchend', (e) => {
        touchEndX = e.changedTouches[0].screenX;
        handleSwipe();
    }, { passive: true });

    function handleSwipe() {
        const diff = touchStartX - touchEndX;
        if (Math.abs(diff) > 50) {
            if (diff > 0) nextSlide();
            else prevSlide();
        }
    }

    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight') nextSlide();
        if (e.key === 'ArrowLeft') prevSlide();
    });
}