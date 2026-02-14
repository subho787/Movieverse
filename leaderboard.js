/* ============================================
   Leaderboard JavaScript
   Real-time leaderboard, badge race, countdown
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    initLeaderboard();
    initBadgeCountdown();
    initLeaderboardRefresh();
});

/* ---------- Leaderboard Rendering ---------- */

function initLeaderboard() {
    const container = document.getElementById('leaderboardContainer');
    if (!container) return;

    loadLeaderboard();
}

function loadLeaderboard() {
    const container = document.getElementById('leaderboardContainer');
    if (!container) return;

    fetch('/api/leaderboard')
        .then(r => r.json())
        .then(data => {
            renderLeaderboard(container, data);
        })
        .catch(() => {
            container.innerHTML = '<p class="text-muted text-center">Failed to load leaderboard</p>';
        });
}

function renderLeaderboard(container, data) {
    const leaderboard = data.leaderboard || [];
    const userRank = data.user_rank;
    const badgeInfo = data.user_badge_info;

    if (!leaderboard.length) {
        container.innerHTML = '<p class="text-muted text-center p-3">No reviewers yet this week. Be the first!</p>';
        return;
    }

    let html = '';

    // Top 3 podium
    const top3 = leaderboard.slice(0, 3);
    html += '<div class="leaderboard-podium">';
    top3.forEach((user, i) => {
        const badges = ['🥇', '🥈', '🥉'];
        const badgeClasses = ['golden', 'silver', 'bronze'];
        const glowClass = `glow-${badgeClasses[i] || ''}`;

        html += `
            <div class="podium-card podium-${i + 1} ${glowClass} leaderboard-entry">
                <div class="podium-rank">${badges[i]}</div>
                <img src="/static/uploads/avatars/${user.avatar || 'default_avatar.png'}"
                     alt="${user.username}" class="podium-avatar">
                <div class="podium-name ${user.badge_type !== 'none' ? 'username-' + user.badge_type : ''}">
                    ${user.username}
                </div>
                <div class="podium-stats">
                    <span class="podium-weekly">${user.week_reviews || 0} this week</span>
                    <span class="podium-total">${user.total_reviews || 0} total</span>
                </div>
            </div>
        `;
    });
    html += '</div>';

    // Rest of leaderboard
    if (leaderboard.length > 3) {
        html += '<div class="leaderboard-list">';
        leaderboard.slice(3).forEach((user, i) => {
            const rank = i + 4;
            const isCurrentUser = data.user_rank === rank;

            html += `
                <div class="leaderboard-row ${isCurrentUser ? 'current-user' : ''} leaderboard-entry">
                    <span class="lb-rank">#${rank}</span>
                    <img src="/static/uploads/avatars/${user.avatar || 'default_avatar.png'}"
                         alt="" class="lb-avatar">
                    <span class="lb-name ${user.badge_type !== 'none' ? 'username-' + user.badge_type : ''}">
                        ${user.username}
                        ${user.badge_type !== 'none' ?
                `<span class="badge badge-${user.badge_type}">${user.badge_type}</span>` : ''}
                    </span>
                    <span class="lb-week">${user.week_reviews || 0} /wk</span>
                    <span class="lb-total">${user.total_reviews || 0} total</span>
                </div>
            `;
        });
        html += '</div>';
    }

    // User position highlight
    if (userRank && badgeInfo) {
        html += `
            <div class="leaderboard-user-info">
                <div class="lb-user-rank">
                    Your Rank: <strong>#${userRank}</strong>
                </div>
                <div class="lb-user-reviews">
                    Reviews this week: <strong>${badgeInfo.weekly_reviews}</strong>
                </div>
                ${userRank > 3 ? `
                    <div class="lb-user-hint">
                        ${badgeInfo.reviews_for_bronze > 0 ?
                `Need <strong>${badgeInfo.reviews_for_bronze - badgeInfo.weekly_reviews + 1}</strong> more reviews for Bronze 🥉` :
                'Keep reviewing to climb up! 💪'}
                    </div>
                ` : ''}
            </div>
        `;
    }

    container.innerHTML = html;
}

/* ---------- Badge Countdown Timer ---------- */

function initBadgeCountdown() {
    const countdownEl = document.getElementById('badgeCountdown');
    if (!countdownEl) return;

    updateCountdown();
    setInterval(updateCountdown, 60000); // Update every minute

    function updateCountdown() {
        const now = new Date();
        const dayOfWeek = now.getDay(); // 0=Sun, 6=Sat
        const daysUntilSunday = (7 - dayOfWeek) % 7 || 7;

        const nextSunday = new Date(now);
        nextSunday.setDate(now.getDate() + daysUntilSunday);
        nextSunday.setHours(0, 0, 0, 0);

        const diff = nextSunday - now;
        const days = Math.floor(diff / (1000 * 60 * 60 * 24));
        const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
        const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));

        countdownEl.innerHTML = `
            <span class="countdown-label">Badge calculation in:</span>
            <span class="countdown-time">
                ${days > 0 ? `<span class="countdown-unit">${days}<small>d</small></span>` : ''}
                <span class="countdown-unit">${hours}<small>h</small></span>
                <span class="countdown-unit">${minutes}<small>m</small></span>
            </span>
        `;
    }
}

/* ---------- Auto Refresh Leaderboard ---------- */

function initLeaderboardRefresh() {
    const container = document.getElementById('leaderboardContainer');
    if (!container) return;

    // Refresh every 30 seconds
    setInterval(() => {
        loadLeaderboard();
    }, 30000);
}