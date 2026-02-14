/* ============================================
   Dark/Light Mode Toggle
   Persists preference in localStorage
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    initThemeToggle();
});

function initThemeToggle() {
    const toggle = document.querySelector('.theme-toggle');
    if (!toggle) return;

    // Load saved preference
    const savedTheme = localStorage.getItem('mv_theme') || 'dark';
    applyTheme(savedTheme);

    toggle.addEventListener('click', function () {
        const currentTheme = document.body.classList.contains('light-mode') ? 'light' : 'dark';
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';

        applyTheme(newTheme);
        localStorage.setItem('mv_theme', newTheme);

        // Notify server
        fetch('/api/set-theme', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ theme: newTheme })
        }).catch(() => {});
    });
}

function applyTheme(theme) {
    if (theme === 'light') {
        document.body.classList.add('light-mode');
    } else {
        document.body.classList.remove('light-mode');
    }

    // Update toggle visual
    const toggle = document.querySelector('.theme-toggle');
    if (toggle) {
        const circle = toggle.querySelector('.theme-toggle-circle');
        if (circle) {
            // CSS handles the transform via body.light-mode class
        }
    }

    // Update Chart.js if charts exist
    if (typeof Chart !== 'undefined') {
        const textColor = theme === 'light' ? '#4a4a6a' : '#a0a0b8';
        const gridColor = theme === 'light' ? 'rgba(0,0,0,0.08)' : 'rgba(255,255,255,0.06)';
        Chart.defaults.color = textColor;
        Chart.defaults.borderColor = gridColor;
    }
}

// Apply theme immediately on load (before DOMContentLoaded)
(function () {
    const saved = localStorage.getItem('mv_theme');
    if (saved === 'light') {
        document.documentElement.classList.add('light-mode');
    }
})();