/* ============================================
   MovieVerse - Main JavaScript
   Core functionality, initialization, utilities
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    // Initialize all components
    initFlashMessages();
    initUserDropdown();
    initScrollReveal();
    initRippleEffect();
    initMobileMenu();
    checkBadgeUpdate();

    // Check login popup for non-logged users
    if (!isLoggedIn()) {
        initLoginPopupTimer();
    }
});

/* ---------- Utility Functions ---------- */

function isLoggedIn() {
    return document.body.dataset.loggedIn === 'true';
}

function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.content : '';
}

function showToast(message, type = 'info') {
    const container = document.querySelector('.flash-container') ||
        createFlashContainer();

    const toast = document.createElement('div');
    toast.className = `flash-message flash-${type}`;
    toast.innerHTML = `
        <span>${getToastIcon(type)}</span>
        <span>${message}</span>
        <button class="flash-close" onclick="this.parentElement.remove()">×</button>
    `;

    container.appendChild(toast);

    // Auto remove after 5 seconds
    setTimeout(() => {
        if (toast.parentElement) {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(100px)';
            setTimeout(() => toast.remove(), 300);
        }
    }, 5000);
}

function getToastIcon(type) {
    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };
    return icons[type] || icons.info;
}

function createFlashContainer() {
    const container = document.createElement('div');
    container.className = 'flash-container';
    document.body.appendChild(container);
    return container;
}

function formatNumber(num) {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function (...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

/* ---------- Flash Messages ---------- */

function initFlashMessages() {
    const flashes = document.querySelectorAll('.flash-message');
    flashes.forEach((flash, i) => {
        flash.style.animationDelay = `${i * 0.1}s`;

        // Close button
        const closeBtn = flash.querySelector('.flash-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                flash.style.opacity = '0';
                flash.style.transform = 'translateX(100px)';
                setTimeout(() => flash.remove(), 300);
            });
        }

        // Auto dismiss
        setTimeout(() => {
            if (flash.parentElement) {
                flash.style.opacity = '0';
                flash.style.transform = 'translateX(100px)';
                setTimeout(() => flash.remove(), 300);
            }
        }, 5000 + (i * 500));
    });
}

/* ---------- User Dropdown ---------- */

function initUserDropdown() {
    const userBtn = document.querySelector('.nav-user');
    const dropdown = document.querySelector('.user-dropdown');

    if (!userBtn || !dropdown) return;

    userBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        dropdown.classList.toggle('active');
    });

    document.addEventListener('click', (e) => {
        if (!dropdown.contains(e.target) && !userBtn.contains(e.target)) {
            dropdown.classList.remove('active');
        }
    });
}

/* ---------- Mobile Menu ---------- */

function initMobileMenu() {
    const menuBtn = document.querySelector('.mobile-menu-btn');
    const sidebar = document.querySelector('.admin-sidebar');

    if (menuBtn && sidebar) {
        menuBtn.addEventListener('click', () => {
            sidebar.classList.toggle('open');
        });
    }

    // Mobile search toggle
    const searchToggle = document.querySelector('.mobile-search-toggle');
    const mobileSearch = document.querySelector('.mobile-search');

    if (searchToggle && mobileSearch) {
        searchToggle.addEventListener('click', () => {
            mobileSearch.classList.toggle('active');
            if (mobileSearch.classList.contains('active')) {
                mobileSearch.querySelector('input').focus();
            }
        });
    }
}

/* ---------- Scroll Reveal ---------- */

function initScrollReveal() {
    const reveals = document.querySelectorAll('.reveal');
    if (!reveals.length) return;

    const revealObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
                revealObserver.unobserve(entry.target);
            }
        });
    }, {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    });

    reveals.forEach(el => revealObserver.observe(el));
}

/* ---------- Ripple Effect ---------- */

function initRippleEffect() {
    document.querySelectorAll('.ripple').forEach(btn => {
        btn.addEventListener('click', function (e) {
            const ripple = document.createElement('span');
            ripple.className = 'ripple-effect';
            const rect = this.getBoundingClientRect();
            ripple.style.left = (e.clientX - rect.left) + 'px';
            ripple.style.top = (e.clientY - rect.top) + 'px';
            this.appendChild(ripple);
            setTimeout(() => ripple.remove(), 600);
        });
    });
}

/* ---------- Badge Check ---------- */

function checkBadgeUpdate() {
    if (!isLoggedIn()) return;

    fetch('/api/user/badge-info')
        .then(r => r.json())
        .then(data => {
            if (data && data.current_badge && data.current_badge !== 'none') {
                const stored = localStorage.getItem('mv_badge');
                if (stored !== data.current_badge) {
                    localStorage.setItem('mv_badge', data.current_badge);
                    if (stored !== null) {
                        showBadgeNotification(data.current_badge);
                    }
                }
            }
        })
        .catch(() => { });
}

function showBadgeNotification(badgeType) {
    const names = {
        golden: '🥇 Golden Badge',
        silver: '🥈 Silver Badge',
        bronze: '🥉 Bronze Badge'
    };
    const name = names[badgeType] || badgeType;
    showToast(`Congratulations! You earned the ${name}!`, 'success');
}

/* ---------- Login Popup Timer ---------- */

function initLoginPopupTimer() {
    const popup = document.getElementById('loginPopup');
    if (!popup) return;

    let dismissed = false;

    function showPopup() {
        if (dismissed || isLoggedIn()) return;

        popup.classList.add('active');
        document.querySelector('.page-wrapper')?.classList.add('blur-background');
        dismissed = true;

        // Auto hide and restart timer
        const closeBtn = popup.querySelector('.login-popup-close');
        const dismissHandler = () => {
            popup.classList.remove('active');
            document.querySelector('.page-wrapper')?.classList.remove('blur-background');
            dismissed = false;

            // Restart 60-second timer
            setTimeout(showPopup, 60000);
        };

        if (closeBtn) {
            closeBtn.addEventListener('click', dismissHandler, { once: true });
        }

        popup.addEventListener('click', (e) => {
            if (e.target === popup) dismissHandler();
        }, { once: true });
    }

    // Initial 60 second timer
    setTimeout(showPopup, 60000);
}

/* ---------- AJAX Helper ---------- */

async function fetchAPI(url, options = {}) {
    const defaults = {
        headers: {
            'Content-Type': 'application/json',
        },
    };

    const config = { ...defaults, ...options };
    if (options.body && typeof options.body === 'object') {
        config.body = JSON.stringify(options.body);
    }

    try {
        const response = await fetch(url, config);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Request failed');
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

/* ---------- Animated Counter ---------- */

function animateCounter(element, target, duration = 1500) {
    let start = 0;
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);

        // Ease out cubic
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.floor(eased * target);

        element.textContent = formatNumber(current);

        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            element.textContent = formatNumber(target);
        }
    }

    requestAnimationFrame(update);
}

/* ---------- Lazy Image Loading ---------- */

function initLazyImages() {
    const images = document.querySelectorAll('img[data-src]');
    if (!images.length) return;

    const imageObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.removeAttribute('data-src');
                img.classList.add('fade-in');
                imageObserver.unobserve(img);
            }
        });
    });

    images.forEach(img => imageObserver.observe(img));
}

/* ---------- Export for other scripts ---------- */

window.MovieVerse = {
    isLoggedIn,
    showToast,
    fetchAPI,
    debounce,
    throttle,
    formatNumber,
    animateCounter,
    initLazyImages
};