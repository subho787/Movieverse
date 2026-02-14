/* ============================================
   Profile Page JavaScript
   Tabs, activity charts, avatar upload, badge
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    initProfileTabs();
    initAvatarUpload();
    initActivityCharts();
    initGenreBarCharts();
    initBadgeDisplay();
});

/* ---------- Profile Tabs ---------- */

function initProfileTabs() {
    const tabs = document.querySelectorAll('.profile-tab');
    const sections = document.querySelectorAll('.profile-section');

    if (!tabs.length) return;

    tabs.forEach(tab => {
        tab.addEventListener('click', function () {
            const target = this.dataset.tab;

            tabs.forEach(t => t.classList.remove('active'));
            sections.forEach(s => s.classList.remove('active'));

            this.classList.add('active');
            const targetSection = document.getElementById(`section-${target}`);
            if (targetSection) {
                targetSection.classList.add('active');
            }
        });
    });

    // Activate first tab
    if (tabs[0]) tabs[0].click();
}

/* ---------- Avatar Upload ---------- */

function initAvatarUpload() {
    const fileInput = document.getElementById('avatarInput');
    const preview = document.querySelector('.avatar-upload-preview');

    if (!fileInput || !preview) return;

    fileInput.addEventListener('change', function () {
        const file = this.files[0];
        if (!file) return;

        // Validate file type
        const validTypes = ['image/jpeg', 'image/jpg'];
        if (!validTypes.includes(file.type)) {
            window.MovieVerse.showToast('Only JPG/JPEG files are allowed', 'error');
            this.value = '';
            return;
        }

        // Validate file size (max 5MB)
        if (file.size > 5 * 1024 * 1024) {
            window.MovieVerse.showToast('File size must be less than 5MB', 'error');
            this.value = '';
            return;
        }

        // Preview
        const reader = new FileReader();
        reader.onload = function (e) {
            preview.src = e.target.result;
        };
        reader.readAsDataURL(file);
    });
}

/* ---------- Activity Charts ---------- */

function initActivityCharts() {
    if (typeof Chart === 'undefined') return;

    // Weekly Activity Chart
    const weeklyChart = document.getElementById('weeklyActivityChart');
    if (weeklyChart) {
        fetch('/api/analytics/user-activity')
            .then(r => r.json())
            .then(data => {
                if (data.error) return;

                const weeklyGenres = data.weekly.genres || [];
                new Chart(weeklyChart, {
                    type: 'doughnut',
                    data: {
                        labels: weeklyGenres.map(g => g.genre),
                        datasets: [{
                            data: weeklyGenres.map(g => g.count),
                            backgroundColor: [
                                '#7c6aef', '#e94560', '#00d68f',
                                '#ffaa00', '#00b4d8', '#e040fb',
                                '#ff6b6b', '#48dbfb'
                            ],
                            borderWidth: 0
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: {
                                    color: '#a0a0b8',
                                    padding: 12,
                                    font: { size: 11 }
                                }
                            }
                        }
                    }
                });
            })
            .catch(() => { });
    }

    // Monthly Review Trend
    const monthlyChart = document.getElementById('monthlyReviewChart');
    if (monthlyChart) {
        fetch('/api/analytics/user-activity')
            .then(r => r.json())
            .then(data => {
                if (data.error) return;

                const monthlyGenres = data.monthly.genres || [];
                new Chart(monthlyChart, {
                    type: 'bar',
                    data: {
                        labels: monthlyGenres.map(g => g.genre),
                        datasets: [{
                            label: 'Reviews',
                            data: monthlyGenres.map(g => g.count),
                            backgroundColor: 'rgba(124, 106, 239, 0.6)',
                            borderColor: '#7c6aef',
                            borderWidth: 1,
                            borderRadius: 4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: { color: '#6a6a80' },
                                grid: { color: 'rgba(255,255,255,0.05)' }
                            },
                            x: {
                                ticks: { color: '#a0a0b8' },
                                grid: { display: false }
                            }
                        },
                        plugins: {
                            legend: {
                                labels: { color: '#a0a0b8' }
                            }
                        }
                    }
                });
            })
            .catch(() => { });
    }
}

/* ---------- Genre Bar Charts ---------- */

function initGenreBarCharts() {
    const bars = document.querySelectorAll('.genre-bar');
    if (!bars.length) return;

    // Get max value
    let maxCount = 0;
    bars.forEach(bar => {
        const count = parseInt(bar.dataset.count) || 0;
        if (count > maxCount) maxCount = count;
    });

    // Animate bars with delay
    bars.forEach((bar, i) => {
        const count = parseInt(bar.dataset.count) || 0;
        const fill = bar.querySelector('.genre-bar-fill');

        if (fill && maxCount > 0) {
            setTimeout(() => {
                fill.style.width = ((count / maxCount) * 100) + '%';
            }, i * 100);
        }
    });
}

/* ---------- Badge Display ---------- */

function initBadgeDisplay() {
    const badgeEl = document.querySelector('.profile-badge-overlay');
    if (!badgeEl) return;

    const badgeType = badgeEl.dataset.badge;
    if (!badgeType || badgeType === 'none') return;

    // Add animation class
    badgeEl.classList.add('badge-award-animation');

    // Add shine effect to profile header based on badge
    const header = document.querySelector('.profile-header');
    if (header) {
        header.classList.add(`${badgeType}-profile`);
        header.classList.add(`${badgeType}-shine`);
    }
}