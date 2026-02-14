/* ============================================
   Movie Comparison JavaScript
   Select movies, build comparison, render charts
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    initCompareSelector();
    initCompareCharts();
    initMovieSelectorModal();
});

let selectedMovies = [];
const MAX_COMPARE = 4;

/* ---------- Compare Selector ---------- */

function initCompareSelector() {
    const slots = document.querySelectorAll('.compare-slot');
    const compareBtn = document.querySelector('.btn-compare');

    if (!slots.length) return;

    // Check URL for pre-selected movies
    const urlParams = new URLSearchParams(window.location.search);
    const idsParam = urlParams.get('ids');
    if (idsParam) {
        // Movies already compared, no need to re-select
        return;
    }

    slots.forEach((slot, index) => {
        slot.addEventListener('click', function () {
            if (this.classList.contains('filled')) return;
            openMovieSelector(index);
        });
    });

    // Remove movie from slot
    document.querySelectorAll('.slot-remove').forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.stopPropagation();
            const slotIndex = parseInt(this.dataset.slot);
            removeFromSlot(slotIndex);
        });
    });

    // Compare button
    if (compareBtn) {
        compareBtn.addEventListener('click', function () {
            if (selectedMovies.length < 2) {
                window.MovieVerse.showToast('Select at least 2 movies', 'warning');
                return;
            }

            const ids = selectedMovies
                .filter(m => m !== null)
                .map(m => m.id)
                .join(',');

            window.location.href = `/compare/${ids}`;
        });
    }
}

function addToSlot(index, movie) {
    selectedMovies[index] = movie;

    const slot = document.querySelectorAll('.compare-slot')[index];
    if (!slot) return;

    slot.classList.add('filled');
    slot.innerHTML = `
        <img class="slot-poster" src="/static/uploads/posters/${movie.poster}" alt="${movie.title}">
        <div class="slot-title">${movie.title}</div>
        <div class="slot-remove" data-slot="${index}" onclick="event.stopPropagation(); removeFromSlot(${index})">✕ Remove</div>
    `;

    updateCompareButton();
}

function removeFromSlot(index) {
    selectedMovies[index] = null;

    const slot = document.querySelectorAll('.compare-slot')[index];
    if (!slot) return;

    slot.classList.remove('filled');
    slot.innerHTML = `
        <div class="add-icon">+</div>
        <div class="add-text">Select Movie</div>
    `;

    slot.addEventListener('click', function () {
        if (!this.classList.contains('filled')) {
            openMovieSelector(index);
        }
    }, { once: true });

    updateCompareButton();
}

function updateCompareButton() {
    const btn = document.querySelector('.btn-compare');
    if (!btn) return;

    const count = selectedMovies.filter(m => m !== null).length;
    btn.disabled = count < 2;
    btn.textContent = `Compare (${count} selected)`;
}

/* ---------- Movie Selector Modal ---------- */

function initMovieSelectorModal() {
    const modal = document.getElementById('movieSelectorModal');
    if (!modal) return;

    const closeBtn = modal.querySelector('.close-modal');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            modal.classList.remove('active');
            document.body.style.overflow = '';
        });
    }

    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
            document.body.style.overflow = '';
        }
    });

    // Search within modal
    const searchInput = modal.querySelector('.movie-selector-search input');
    if (searchInput) {
        searchInput.addEventListener('input', function () {
            const query = this.value.toLowerCase();
            modal.querySelectorAll('.movie-selector-item').forEach(item => {
                const title = item.querySelector('.info h6')?.textContent.toLowerCase() || '';
                item.style.display = title.includes(query) ? 'flex' : 'none';
            });
        });
    }
}

let currentSlotIndex = 0;

function openMovieSelector(slotIndex) {
    currentSlotIndex = slotIndex;

    const modal = document.getElementById('movieSelectorModal');
    if (!modal) return;

    const list = modal.querySelector('.movie-selector-list');
    if (!list) return;

    // Load movies
    fetch('/api/movies/all-minimal')
        .then(r => r.json())
        .then(data => {
            const selectedIds = selectedMovies
                .filter(m => m !== null)
                .map(m => m.id);

            list.innerHTML = data.movies
                .filter(m => !selectedIds.includes(m.id))
                .map(movie => `
                    <div class="movie-selector-item" onclick="selectMovie(${movie.id}, '${escapeAttr(movie.title)}', '${movie.poster}')">
                        <img src="/static/uploads/posters/${movie.poster}" alt="">
                        <div class="info">
                            <h6>${movie.title}</h6>
                            <span>★ ${movie.total_user_rating || 0}</span>
                        </div>
                    </div>
                `).join('');

            modal.classList.add('active');
            document.body.style.overflow = 'hidden';

            // Focus search
            const searchInput = modal.querySelector('.movie-selector-search input');
            if (searchInput) {
                searchInput.value = '';
                searchInput.focus();
            }
        })
        .catch(() => {
            window.MovieVerse.showToast('Failed to load movies', 'error');
        });
}

function selectMovie(id, title, poster) {
    addToSlot(currentSlotIndex, { id, title, poster });

    const modal = document.getElementById('movieSelectorModal');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

function escapeAttr(text) {
    return text.replace(/'/g, "\\'").replace(/"/g, '&quot;');
}

/* ---------- Comparison Charts ---------- */

function initCompareCharts() {
    const chartContainer = document.getElementById('compareRadarChart');
    if (!chartContainer || typeof Chart === 'undefined') return;

    const movieEls = document.querySelectorAll('.compare-movie-data');
    if (!movieEls.length) return;

    const movies = [];
    movieEls.forEach(el => {
        movies.push({
            title: el.dataset.title,
            story: parseFloat(el.dataset.story) || 0,
            acting: parseFloat(el.dataset.acting) || 0,
            direction: parseFloat(el.dataset.direction) || 0,
            music: parseFloat(el.dataset.music) || 0,
            overall: parseFloat(el.dataset.overall) || 0
        });
    });

    const colors = [
        'rgba(124, 106, 239, 0.7)',
        'rgba(233, 69, 96, 0.7)',
        'rgba(0, 214, 143, 0.7)',
        'rgba(255, 170, 0, 0.7)'
    ];

    const bgColors = [
        'rgba(124, 106, 239, 0.15)',
        'rgba(233, 69, 96, 0.15)',
        'rgba(0, 214, 143, 0.15)',
        'rgba(255, 170, 0, 0.15)'
    ];

    const datasets = movies.map((movie, i) => ({
        label: movie.title,
        data: [movie.overall, movie.story, movie.acting, movie.direction, movie.music],
        borderColor: colors[i],
        backgroundColor: bgColors[i],
        borderWidth: 2,
        pointBackgroundColor: colors[i]
    }));

    new Chart(chartContainer, {
        type: 'radar',
        data: {
            labels: ['Overall', 'Story', 'Acting', 'Direction', 'Music'],
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    beginAtZero: true,
                    max: 5,
                    ticks: {
                        stepSize: 1,
                        color: '#6a6a80'
                    },
                    grid: {
                        color: 'rgba(255,255,255,0.1)'
                    },
                    pointLabels: {
                        color: '#a0a0b8',
                        font: { size: 12, weight: '600' }
                    }
                }
            },
            plugins: {
                legend: {
                    labels: {
                        color: '#e8e8f0',
                        font: { size: 12 }
                    }
                }
            }
        }
    });
}