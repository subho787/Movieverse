/* ============================================
   Login Popup JavaScript
   Shows popup every 60 seconds for non-logged users
   Background blur effect, hidden countdown
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    initLoginPopup();
});

function initLoginPopup() {
    // Only for non-logged-in users
    if (document.body.dataset.loggedIn === 'true') return;

    const popup = document.getElementById('loginPopup');
    if (!popup) return;

    const overlay = popup;
    const closeBtn = popup.querySelector('.login-popup-close');
    const pageWrapper = document.querySelector('.page-wrapper');

    let popupTimer = null;
    let isPopupVisible = false;
    const POPUP_INTERVAL = 60000; // 60 seconds / 1 minute

    // Start the hidden countdown
    startCountdown();

    function startCountdown() {
        // Background countdown - user cannot see this
        popupTimer = setTimeout(() => {
            showPopup();
        }, POPUP_INTERVAL);
    }

    function showPopup() {
        if (isPopupVisible) return;
        if (document.body.dataset.loggedIn === 'true') return;

        isPopupVisible = true;

        // Blur background
        if (pageWrapper) {
            pageWrapper.classList.add('blur-background');
        }

        // Show popup with animation
        overlay.classList.add('active');
        overlay.style.display = 'flex';

        const popupCard = overlay.querySelector('.login-popup');
        if (popupCard) {
            popupCard.classList.add('modal-enter');
        }
    }

    function hidePopup() {
        isPopupVisible = false;

        // Remove blur
        if (pageWrapper) {
            pageWrapper.classList.remove('blur-background');
        }

        // Hide popup
        const popupCard = overlay.querySelector('.login-popup');
        if (popupCard) {
            popupCard.classList.remove('modal-enter');
            popupCard.classList.add('modal-exit');
        }

        setTimeout(() => {
            overlay.classList.remove('active');
            overlay.style.display = 'none';
            if (popupCard) popupCard.classList.remove('modal-exit');

            // Restart countdown for next popup
            startCountdown();
        }, 200);
    }

    // Close button
    if (closeBtn) {
        closeBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            hidePopup();
        });
    }

    // Click outside popup to close
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            hidePopup();
        }
    });

    // Escape key to close
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isPopupVisible) {
            hidePopup();
        }
    });

    // Stop popup if user logs in during the session
    window.addEventListener('storage', (e) => {
        if (e.key === 'mv_logged_in' && e.newValue === 'true') {
            if (popupTimer) clearTimeout(popupTimer);
            hidePopup();
        }
    });
}