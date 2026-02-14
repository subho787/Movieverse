/* ============================================
   Charts JavaScript
   Chart.js rendering for analytics & dashboards
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    if (typeof Chart === 'undefined') return;

    // Set global Chart.js defaults
    Chart.defaults.color = '#a0a0b8';
    Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
    Chart.defaults.font.family = "'Inter', 'Segoe UI', sans-serif";

    initMonthlyReviewChart();
    initGenrePopularityChart();
    initWebsiteGrowthChart();
    initMonthlyGrowthChart();
    initRatingDistributionChart();
    initSentimentPieChart();
    initMovieMonthlyTrend();
});

/* ---------- Monthly Review Bar Chart ---------- */

function initMonthlyReviewChart() {
    const ctx = document.getElementById('monthlyReviewBarChart');
    if (!ctx) return;

    fetch('/api/analytics/monthly-reviews')
        .then(r => r.json())
        .then(data => {
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: 'Reviews',
                        data: data.data,
                        backgroundColor: createGradientBar(ctx, '#7c6aef', '#e94560'),
                        borderRadius: 6,
                        borderSkipped: false,
                        barThickness: 28
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: {
                        duration: 1500,
                        easing: 'easeOutQuart'
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { color: '#6a6a80', stepSize: 5 },
                            grid: { color: 'rgba(255,255,255,0.04)' }
                        },
                        x: {
                            ticks: { color: '#a0a0b8', maxRotation: 45 },
                            grid: { display: false }
                        }
                    },
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            backgroundColor: '#1a1a2e',
                            titleColor: '#e8e8f0',
                            bodyColor: '#a0a0b8',
                            borderColor: '#2a2a40',
                            borderWidth: 1,
                            cornerRadius: 8,
                            padding: 12
                        }
                    }
                }
            });
        }).catch(() => {});
}

/* ---------- Genre Popularity Pie/Doughnut ---------- */

function initGenrePopularityChart() {
    const ctx = document.getElementById('genrePieChart');
    if (!ctx) return;

    fetch('/api/analytics/genre-popularity')
        .then(r => r.json())
        .then(data => {
            const colors = [
                '#7c6aef', '#e94560', '#00d68f', '#ffaa00',
                '#00b4d8', '#e040fb', '#ff6b6b', '#48dbfb',
                '#feca57', '#5f27cd', '#01a3a4', '#f368e0',
                '#ee5a24', '#0abde3', '#10ac84', '#576574'
            ];

            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.labels,
                    datasets: [{
                        data: data.movie_counts,
                        backgroundColor: colors.slice(0, data.labels.length),
                        borderWidth: 0,
                        hoverOffset: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: {
                        animateRotate: true,
                        duration: 1500
                    },
                    cutout: '60%',
                    plugins: {
                        legend: {
                            position: 'right',
                            labels: {
                                color: '#a0a0b8',
                                padding: 10,
                                font: { size: 11 },
                                usePointStyle: true,
                                pointStyleWidth: 10
                            }
                        },
                        tooltip: {
                            backgroundColor: '#1a1a2e',
                            borderColor: '#2a2a40',
                            borderWidth: 1,
                            cornerRadius: 8,
                            callbacks: {
                                label: function(context) {
                                    const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                    const pct = ((context.parsed / total) * 100).toFixed(1);
                                    return ` ${context.label}: ${context.parsed} movies (${pct}%)`;
                                }
                            }
                        }
                    }
                }
            });
        }).catch(() => {});
}

/* ---------- Website Growth Line Chart ---------- */

function initWebsiteGrowthChart() {
    const ctx = document.getElementById('websiteGrowthChart');
    if (!ctx) return;

    fetch('/api/analytics/website-growth')
        .then(r => r.json())
        .then(data => {
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.labels,
                    datasets: [
                        {
                            label: 'Total Users',
                            data: data.users,
                            borderColor: '#7c6aef',
                            backgroundColor: 'rgba(124, 106, 239, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2,
                            pointRadius: 3,
                            pointBackgroundColor: '#7c6aef'
                        },
                        {
                            label: 'Total Reviews',
                            data: data.reviews,
                            borderColor: '#e94560',
                            backgroundColor: 'rgba(233, 69, 96, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2,
                            pointRadius: 3,
                            pointBackgroundColor: '#e94560'
                        },
                        {
                            label: 'Total Movies',
                            data: data.movies,
                            borderColor: '#00d68f',
                            backgroundColor: 'rgba(0, 214, 143, 0.1)',
                            fill: true,
                            tension: 0.4,
                            borderWidth: 2,
                            pointRadius: 3,
                            pointBackgroundColor: '#00d68f'
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: { duration: 2000, easing: 'easeOutCubic' },
                    interaction: { intersect: false, mode: 'index' },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { color: '#6a6a80' },
                            grid: { color: 'rgba(255,255,255,0.04)' }
                        },
                        x: {
                            ticks: { color: '#a0a0b8', maxTicksLimit: 10 },
                            grid: { display: false }
                        }
                    },
                    plugins: {
                        legend: {
                            labels: { color: '#a0a0b8', usePointStyle: true, padding: 16 }
                        },
                        tooltip: {
                            backgroundColor: '#1a1a2e',
                            borderColor: '#2a2a40',
                            borderWidth: 1,
                            cornerRadius: 8
                        }
                    }
                }
            });
        }).catch(() => {});
}

/* ---------- Monthly Growth Chart ---------- */

function initMonthlyGrowthChart() {
    const ctx = document.getElementById('monthlyGrowthChart');
    if (!ctx) return;

    fetch('/api/analytics/monthly-growth')
        .then(r => r.json())
        .then(data => {
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.labels,
                    datasets: [
                        {
                            label: 'New Users',
                            data: data.new_users,
                            backgroundColor: 'rgba(124, 106, 239, 0.7)',
                            borderRadius: 4,
                            barPercentage: 0.6
                        },
                        {
                            label: 'Total Reviews',
                            data: data.reviews,
                            backgroundColor: 'rgba(233, 69, 96, 0.7)',
                            borderRadius: 4,
                            barPercentage: 0.6
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: { duration: 1500 },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { color: '#6a6a80' },
                            grid: { color: 'rgba(255,255,255,0.04)' }
                        },
                        x: {
                            ticks: { color: '#a0a0b8' },
                            grid: { display: false }
                        }
                    },
                    plugins: {
                        legend: {
                            labels: { color: '#a0a0b8', usePointStyle: true }
                        }
                    }
                }
            });
        }).catch(() => {});
}

/* ---------- Rating Distribution (Movie Detail) ---------- */

function initRatingDistributionChart() {
    const ctx = document.getElementById('ratingDistChart');
    if (!ctx) return;

    const movieId = ctx.dataset.movieId;
    if (!movieId) return;

    fetch(`/api/analytics/movie/${movieId}/stats`)
        .then(r => r.json())
        .then(data => {
            const dist = data.rating_distribution;

            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: dist.labels.map(l => l + ' ★'),
                    datasets: [{
                        label: 'Reviews',
                        data: dist.data,
                        backgroundColor: [
                            '#ff3d71', '#ff6b6b', '#ffaa00', '#00d68f', '#7c6aef'
                        ],
                        borderRadius: 4,
                        barThickness: 30
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y',
                    animation: { duration: 1200 },
                    scales: {
                        x: {
                            beginAtZero: true,
                            ticks: { color: '#6a6a80', stepSize: 1 },
                            grid: { color: 'rgba(255,255,255,0.04)' }
                        },
                        y: {
                            ticks: { color: '#a0a0b8' },
                            grid: { display: false }
                        }
                    },
                    plugins: { legend: { display: false } }
                }
            });
        }).catch(() => {});
}

/* ---------- Sentiment Pie Chart (Movie Detail) ---------- */

function initSentimentPieChart() {
    const ctx = document.getElementById('sentimentPieChart');
    if (!ctx) return;

    const movieId = ctx.dataset.movieId;
    if (!movieId) return;

    fetch(`/api/analytics/movie/${movieId}/stats`)
        .then(r => r.json())
        .then(data => {
            const sent = data.sentiments;

            new Chart(ctx, {
                type: 'pie',
                data: {
                    labels: sent.labels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
                    datasets: [{
                        data: sent.data,
                        backgroundColor: ['#00d68f', '#ffaa00', '#ff3d71'],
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
                                usePointStyle: true,
                                padding: 16
                            }
                        }
                    }
                }
            });
        }).catch(() => {});
}

/* ---------- Movie Monthly Trend (Movie Detail) ---------- */

function initMovieMonthlyTrend() {
    const ctx = document.getElementById('movieMonthlyTrend');
    if (!ctx) return;

    const movieId = ctx.dataset.movieId;
    if (!movieId) return;

    fetch(`/api/analytics/movie/${movieId}/stats`)
        .then(r => r.json())
        .then(data => {
            const trend = data.monthly_trend;

            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: trend.labels,
                    datasets: [
                        {
                            label: 'Reviews',
                            data: trend.counts,
                            borderColor: '#7c6aef',
                            backgroundColor: 'rgba(124, 106, 239, 0.1)',
                            fill: true,
                            tension: 0.4,
                            yAxisID: 'y'
                        },
                        {
                            label: 'Avg Rating',
                            data: trend.ratings,
                            borderColor: '#ffaa00',
                            borderDash: [5, 5],
                            tension: 0.4,
                            yAxisID: 'y1'
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: { intersect: false, mode: 'index' },
                    scales: {
                        y: {
                            beginAtZero: true,
                            position: 'left',
                            ticks: { color: '#7c6aef' },
                            grid: { color: 'rgba(255,255,255,0.04)' }
                        },
                        y1: {
                            beginAtZero: true,
                            max: 5,
                            position: 'right',
                            ticks: { color: '#ffaa00' },
                            grid: { display: false }
                        },
                        x: {
                            ticks: { color: '#a0a0b8' },
                            grid: { display: false }
                        }
                    },
                    plugins: {
                        legend: {
                            labels: { color: '#a0a0b8', usePointStyle: true }
                        }
                    }
                }
            });
        }).catch(() => {});
}

/* ---------- Gradient Helper ---------- */

function createGradientBar(ctx, color1, color2) {
    const chart = ctx.getContext('2d');
    const gradient = chart.createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, color1);
    gradient.addColorStop(1, color2);
    return gradient;
}