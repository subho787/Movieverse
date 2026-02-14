/* ============================================
   Movie Page JavaScript
   Detail page interactions, watchlist, characters
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    initReadMore();
    initWatchlistButtons();
    initFavoriteButtons();
    initCharacterVoting();
    initTrailerToggle();
    initMovieCardLinks();
});

/* ---------- Read More / Less ---------- */

function initReadMore() {
    const descEl = document.querySelector('.movie-description');
    const readMoreBtn = document.querySelector('.read-more-btn');

    if (!descEl || !readMoreBtn) return;

    // Check if text overflows
    if (descEl.scrollHeight <= descEl.clientHeight) {
        readMoreBtn.style.display = 'none';
        return;
    }

    readMoreBtn.addEventListener('click', function () {
        descEl.classList.toggle('expanded');
        this.textContent = descEl.classList.contains('expanded')
            ? 'Show Less' : 'Read More';
    });
}

/* ---------- Watchlist Toggle ---------- */

function initWatchlistButtons() {
    document.querySelectorAll('.btn-watchlist').forEach(btn => {
        btn.addEventListener('click', function () {
            if (!window.MovieVerse.isLoggedIn()) {
                window.MovieVerse.showToast('Please login to add to watchlist', 'warning');
                return;
            }

            const movieId = this.dataset.movieId;

            fetch('/toggle-watchlist', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    movie_id: movieId,
                    list_type: 'watch_later'
                })
            })
                .then(r => r.json())
                .then(data => {
                    if (data.status === 'added') {
                        this.classList.add('active');
                        this.innerHTML = '✓ In Watchlist';
                        window.MovieVerse.showToast('Added to Watchlist!', 'success');
                    } else if (data.status === 'removed') {
                        this.classList.remove('active');
                        this.innerHTML = '+ Watchlist';
                        window.MovieVerse.showToast('Removed from Watchlist', 'info');
                    }
                })
                .catch(() => {
                    window.MovieVerse.showToast('Failed to update watchlist', 'error');
                });
        });
    });
}

/* ---------- Favorite Toggle ---------- */

function initFavoriteButtons() {
    document.querySelectorAll('.btn-favorite').forEach(btn => {
        btn.addEventListener('click', function () {
            if (!window.MovieVerse.isLoggedIn()) {
                window.MovieVerse.showToast('Please login to add to favorites', 'warning');
                return;
            }

            const movieId = this.dataset.movieId;

            fetch('/toggle-watchlist', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    movie_id: movieId,
                    list_type: 'favorite'
                })
            })
                .then(r => r.json())
                .then(data => {
                    if (data.status === 'added') {
                        this.classList.add('active');
                        this.innerHTML = '❤ Favorited';
                        window.MovieVerse.showToast('Added to Favorites!', 'success');
                    } else if (data.status === 'removed') {
                        this.classList.remove('active');
                        this.innerHTML = '♡ Favorite';
                        window.MovieVerse.showToast('Removed from Favorites', 'info');
                    }
                })
                .catch(() => {
                    window.MovieVerse.showToast('Failed to update favorites', 'error');
                });
        });
    });
}

/* ---------- Character Voting ---------- */

function initCharacterVoting() {
    document.querySelectorAll('.character-vote-btn').forEach(btn => {
        btn.addEventListener('click', function () {
            if (!window.MovieVerse.isLoggedIn()) {
                window.MovieVerse.showToast('Please login to vote', 'warning');
                return;
            }

            const movieId = this.dataset.movieId;
            const characterName = this.dataset.character;

            fetch(`/movie/${movieId}/vote-character`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ character_name: characterName })
            })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        // Remove voted class from all buttons
                        document.querySelectorAll('.character-vote-btn').forEach(b => {
                            b.classList.remove('voted');
                        });
                        this.classList.add('voted');

                        // Update chart bars
                        updateCharacterBars(data.votes);
                        window.MovieVerse.showToast('Vote recorded!', 'success');
                    }
                })
                .catch(() => {
                    window.MovieVerse.showToast('Failed to vote', 'error');
                });
        });
    });
}

function updateCharacterBars(votes) {
    const maxVotes = votes.length > 0 ?
        Math.max(...votes.map(v => v.vote_count)) : 1;

    votes.forEach(vote => {
        const bar = document.querySelector(
            `.character-bar[data-character="${vote.character_name}"]`
        );
        if (bar) {
            const fill = bar.querySelector('.character-bar-fill');
            const count = bar.querySelector('.character-bar-count');
            if (fill) {
                fill.style.width = ((vote.vote_count / maxVotes) * 100) + '%';
            }
            if (count) {
                count.textContent = vote.vote_count + ' votes';
            }
        }
    });
}

/* ---------- Trailer Toggle ---------- */

function initTrailerToggle() {
    const trailerBtn = document.querySelector('.btn-trailer');
    const trailerContainer = document.querySelector('.trailer-container');

    if (!trailerBtn || !trailerContainer) return;

    trailerBtn.addEventListener('click', function () {
        trailerContainer.classList.toggle('d-none');
        this.textContent = trailerContainer.classList.contains('d-none')
            ? '▶ Watch Trailer' : '✕ Hide Trailer';

        if (!trailerContainer.classList.contains('d-none')) {
            trailerContainer.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    });
}

/* ---------- Movie Card Links ---------- */

function initMovieCardLinks() {
    document.querySelectorAll('.movie-card[data-movie-id]').forEach(card => {
        card.addEventListener('click', function () {
            const movieId = this.dataset.movieId;
            if (movieId) {
                window.location.href = `/movie/${movieId}`;
            }
        });
    });
}