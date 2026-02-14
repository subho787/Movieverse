/* ============================================
   Search & Filter JavaScript
   Autocomplete, search types, filter panel
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    initSearchAutocomplete();
    initSearchTypeToggle();
    initFilterPanel();
    initFilterPresets();
});

/* ---------- Search Autocomplete ---------- */

function initSearchAutocomplete() {
    const searchInput = document.querySelector('.navbar-search input');
    const dropdown = document.querySelector('.search-dropdown');

    if (!searchInput || !dropdown) return;

    let currentRequest = null;

    searchInput.addEventListener('input', function () {
        const query = this.value.trim();

        if (query.length < 2) {
            dropdown.classList.remove('active');
            dropdown.innerHTML = '';
            return;
        }

        // Cancel previous request
        if (currentRequest) currentRequest.abort();

        const controller = new AbortController();
        currentRequest = controller;

        fetch(`/api/movies/search-autocomplete?q=${encodeURIComponent(query)}`, {
            signal: controller.signal
        })
            .then(r => r.json())
            .then(results => {
                if (!results.length) {
                    dropdown.classList.remove('active');
                    return;
                }

                dropdown.innerHTML = results.map(item => `
                    <div class="search-item" onclick="handleSearchItemClick('${item.type}', '${item.id}', '${escapeHtml(item.title)}')">
                        ${item.poster && item.type === 'movie' ?
                        `<img src="/static/uploads/posters/${item.poster}" alt="">` :
                        `<div style="width:40px;height:55px;background:var(--bg-tertiary);border-radius:4px;display:flex;align-items:center;justify-content:center;font-size:1.2rem;">
                                ${item.type === 'actor' ? '🎭' : item.type === 'director' ? '🎬' : '🎥'}
                            </div>`
                    }
                        <div class="search-item-info">
                            <h6>${escapeHtml(item.title)}</h6>
                            <span>
                                <span class="search-type-badge">${item.type}</span>
                                ${item.year ? ` • ${item.year}` : ''}
                            </span>
                        </div>
                    </div>
                `).join('');

                // Add "View All Results" link
                dropdown.innerHTML += `
                    <div class="search-item" style="justify-content:center;color:var(--accent-primary);font-weight:600;"
                         onclick="window.location.href='/search?q=${encodeURIComponent(query)}'">
                        View all results for "${escapeHtml(query)}" →
                    </div>
                `;

                dropdown.classList.add('active');
            })
            .catch(err => {
                if (err.name !== 'AbortError') {
                    dropdown.classList.remove('active');
                }
            });
    });

    // Close dropdown on outside click
    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !dropdown.contains(e.target)) {
            dropdown.classList.remove('active');
        }
    });

    // Handle Enter key
    searchInput.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            const query = this.value.trim();
            if (query) {
                window.location.href = `/search?q=${encodeURIComponent(query)}`;
            }
        }
    });

    // Handle Escape key
    searchInput.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            dropdown.classList.remove('active');
            this.blur();
        }
    });
}

function handleSearchItemClick(type, id, title) {
    if (type === 'movie' && id !== '0') {
        window.location.href = `/movie/${id}`;
    } else if (type === 'actor') {
        window.location.href = `/search?q=${encodeURIComponent(title)}&type=actor`;
    } else if (type === 'director') {
        window.location.href = `/search?q=${encodeURIComponent(title)}&type=director`;
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/* ---------- Search Type Toggle ---------- */

function initSearchTypeToggle() {
    const typeBtns = document.querySelectorAll('.search-type-btn');
    const typeInput = document.getElementById('searchType');

    typeBtns.forEach(btn => {
        btn.addEventListener('click', function () {
            typeBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            if (typeInput) {
                typeInput.value = this.dataset.type;
            }
        });
    });
}

/* ---------- Filter Panel ---------- */

function initFilterPanel() {
    const filterToggle = document.querySelector('.filter-toggle-btn');
    const filterPanel = document.querySelector('.filter-panel');

    if (filterToggle && filterPanel) {
        filterToggle.addEventListener('click', () => {
            filterPanel.classList.toggle('d-none');
        });
    }

    // Load filter options dynamically
    loadFilterOptions();

    // Apply filter button
    const applyBtn = document.querySelector('.btn-apply-filter');
    if (applyBtn) {
        applyBtn.addEventListener('click', applyFilters);
    }

    // Clear filter button
    const clearBtn = document.querySelector('.btn-clear-filter');
    if (clearBtn) {
        clearBtn.addEventListener('click', clearFilters);
    }
}

function loadFilterOptions() {
    fetch('/api/movies/filter-options')
        .then(r => r.json())
        .then(data => {
            populateSelect('filterGenre', data.genres);
            populateSelect('filterLanguage', data.languages);
            populateSelect('filterYear', data.years);
            populateSelect('filterType', data.types);

            // Restore active filters from URL
            const params = new URLSearchParams(window.location.search);
            setSelectValue('filterGenre', params.get('genre'));
            setSelectValue('filterLanguage', params.get('language'));
            setSelectValue('filterYear', params.get('year'));
            setSelectValue('filterType', params.get('movie_type'));
            setSelectValue('filterRating', params.get('min_rating'));
        })
        .catch(() => { });
}

function populateSelect(id, options) {
    const select = document.getElementById(id);
    if (!select || !options) return;

    // Keep first option (All)
    const firstOption = select.querySelector('option');

    select.innerHTML = '';
    if (firstOption) select.appendChild(firstOption);

    options.forEach(opt => {
        const option = document.createElement('option');
        option.value = opt;
        option.textContent = opt;
        select.appendChild(option);
    });
}

function setSelectValue(id, value) {
    const select = document.getElementById(id);
    if (select && value) {
        select.value = value;
    }
}

function applyFilters() {
    const params = new URLSearchParams();

    const genre = document.getElementById('filterGenre')?.value;
    const language = document.getElementById('filterLanguage')?.value;
    const year = document.getElementById('filterYear')?.value;
    const rating = document.getElementById('filterRating')?.value;
    const type = document.getElementById('filterType')?.value;

    if (genre) params.set('genre', genre);
    if (language) params.set('language', language);
    if (year) params.set('year', year);
    if (rating) params.set('min_rating', rating);
    if (type) params.set('movie_type', type);

    window.location.href = `/filter?${params.toString()}`;
}

function clearFilters() {
    window.location.href = '/movies';
}

/* ---------- Filter Presets ---------- */

function initFilterPresets() {
    document.querySelectorAll('.filter-preset').forEach(btn => {
        btn.addEventListener('click', function () {
            const genre = this.dataset.genre || '';
            const language = this.dataset.language || '';

            const params = new URLSearchParams();
            if (genre) params.set('genre', genre);
            if (language) params.set('language', language);

            window.location.href = `/filter?${params.toString()}`;
        });
    });
}