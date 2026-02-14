/* ============================================
   Star Rating Animation & Display
   Interactive star ratings with smooth animations
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    initStarDisplays();
    initInteractiveStars();
});

/* ---------- Static Star Displays ---------- */

function initStarDisplays() {
    document.querySelectorAll('.stars-display').forEach(container => {
        const rating = parseFloat(container.dataset.rating) || 0;
        const max = parseInt(container.dataset.max) || 5;
        renderStars(container, rating, max);
    });
}

function renderStars(container, rating, max) {
    container.innerHTML = '';

    for (let i = 1; i <= max; i++) {
        const star = document.createElement('span');
        star.className = 'star';

        if (i <= Math.floor(rating)) {
            star.className += ' filled';
            star.innerHTML = '★';
        } else if (i === Math.ceil(rating) && rating % 1 >= 0.3) {
            star.className += ' half';
            star.innerHTML = '★';
        } else {
            star.innerHTML = '☆';
        }

        // Add entrance animation with delay
        star.style.animationDelay = `${(i - 1) * 0.05}s`;
        star.classList.add('fade-in');

        container.appendChild(star);
    }

    // Add rating number
    if (container.dataset.showNumber !== 'false') {
        const numSpan = document.createElement('span');
        numSpan.className = 'rating-number';
        numSpan.textContent = rating.toFixed(1);
        container.appendChild(numSpan);
    }
}

/* ---------- Interactive Star Ratings (for forms) ---------- */

function initInteractiveStars() {
    document.querySelectorAll('.star-rating-interactive').forEach(container => {
        const stars = container.querySelectorAll('.interactive-star');
        const hiddenInput = container.querySelector('input[type="hidden"]');
        let currentRating = 0;

        stars.forEach((star, index) => {
            const value = index + 1;

            // Hover effect
            star.addEventListener('mouseenter', () => {
                highlightInteractiveStars(stars, value);
            });

            // Click to select
            star.addEventListener('click', () => {
                currentRating = value;
                if (hiddenInput) hiddenInput.value = value;

                // Animate the clicked star
                star.classList.add('star-animate');
                setTimeout(() => star.classList.remove('star-animate'), 300);

                // Play fill animation for all stars up to current
                stars.forEach((s, i) => {
                    if (i < value) {
                        setTimeout(() => {
                            s.classList.add('star-fill-animate');
                            setTimeout(() => s.classList.remove('star-fill-animate'), 500);
                        }, i * 50);
                    }
                });

                highlightInteractiveStars(stars, value);
            });
        });

        // Reset on mouse leave
        container.addEventListener('mouseleave', () => {
            highlightInteractiveStars(stars, currentRating);
        });
    });
}

function highlightInteractiveStars(stars, value) {
    stars.forEach((star, index) => {
        if (index < value) {
            star.classList.add('filled');
            star.innerHTML = '★';
            star.style.color = 'var(--accent-warning)';
        } else {
            star.classList.remove('filled');
            star.innerHTML = '☆';
            star.style.color = 'var(--text-muted)';
        }
    });
}

/* ---------- Star Rating with Labels ---------- */

function createStarRatingWithLabel(containerId, name, label) {
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = `
        <div class="rating-input-item">
            <label>${label}</label>
            <div class="star-rating-input" id="starInput_${name}">
                ${[5, 4, 3, 2, 1].map(val => `
                    <input type="radio" id="${name}_${val}" name="${name}" value="${val}">
                    <label for="${name}_${val}" title="${val} stars">★</label>
                `).join('')}
            </div>
        </div>
    `;
}

// Export for use in other scripts
window.StarRating = {
    renderStars,
    initStarDisplays,
    createStarRatingWithLabel
};