/* ============================================
   Admin Panel JavaScript
   Movie management, review moderation, user actions
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    initAdminSidebar();
    initPosterPreview();
    initDeleteConfirmations();
    initReviewModeration();
    initUserSearch();
    initBanConfirmation();
    initReportActions();
    initExportButtons();
});

/* ---------- Admin Sidebar ---------- */

function initAdminSidebar() {
    const toggleBtn = document.querySelector('.admin-sidebar-toggle');
    const sidebar = document.querySelector('.admin-sidebar');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => {
            sidebar.classList.toggle('open');
        });
    }

    // Highlight active page
    const currentPath = window.location.pathname;
    document.querySelectorAll('.admin-nav-item').forEach(item => {
        if (item.getAttribute('href') === currentPath) {
            item.classList.add('active');
        }
    });
}

/* ---------- Poster Preview ---------- */

function initPosterPreview() {
    const fileInput = document.getElementById('moviePoster');
    const preview = document.querySelector('.poster-preview img');
    const previewWrapper = document.querySelector('.poster-preview');

    if (!fileInput) return;

    fileInput.addEventListener('change', function () {
        const file = this.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = function (e) {
            if (preview) {
                preview.src = e.target.result;
                preview.style.display = 'block';
            }
            if (previewWrapper) {
                const text = previewWrapper.querySelector('.upload-text');
                if (text) text.style.display = 'none';
            }
        };
        reader.readAsDataURL(file);
    });

    // Click to upload
    if (previewWrapper && fileInput) {
        previewWrapper.addEventListener('click', () => fileInput.click());
    }
}

/* ---------- Delete Confirmations ---------- */

function initDeleteConfirmations() {
    document.querySelectorAll('.btn-delete-movie').forEach(btn => {
        btn.addEventListener('click', function (e) {
            const title = this.dataset.title || 'this movie';
            if (!confirm(`Are you sure you want to delete "${title}"? This action cannot be undone.`)) {
                e.preventDefault();
            }
        });
    });

    document.querySelectorAll('.btn-delete-review').forEach(btn => {
        btn.addEventListener('click', function (e) {
            if (!confirm('Are you sure you want to delete this review?')) {
                e.preventDefault();
            }
        });
    });
}

/* ---------- Review Moderation ---------- */

function initReviewModeration() {
    // Approve review
    document.querySelectorAll('.btn-approve-review').forEach(btn => {
        btn.addEventListener('click', function () {
            const reviewId = this.dataset.reviewId;
            const form = document.createElement('form');
            form.method = 'POST';
            form.action = `/admin/reviews/approve/${reviewId}`;
            document.body.appendChild(form);
            form.submit();
        });
    });

    // Reject review with reason
    document.querySelectorAll('.btn-reject-review').forEach(btn => {
        btn.addEventListener('click', function () {
            const reviewId = this.dataset.reviewId;
            const reason = prompt('Rejection reason (optional):');

            if (reason !== null) {
                const form = document.createElement('form');
                form.method = 'POST';
                form.action = `/admin/reviews/reject/${reviewId}`;

                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = 'reason';
                input.value = reason || 'Rejected by admin';
                form.appendChild(input);

                document.body.appendChild(form);
                form.submit();
            }
        });
    });

    // View tabs (all / pending)
    document.querySelectorAll('.review-view-tab').forEach(tab => {
        tab.addEventListener('click', function () {
            const view = this.dataset.view;
            window.location.href = `/admin/reviews?view=${view}`;
        });
    });
}

/* ---------- User Search in Admin ---------- */

function initUserSearch() {
    const searchForm = document.getElementById('adminUserSearch');
    if (!searchForm) return;

    const input = searchForm.querySelector('input');
    if (!input) return;

    // Search on Enter
    input.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            const query = this.value.trim();
            if (query) {
                window.location.href = `/admin/users?q=${encodeURIComponent(query)}`;
            }
        }
    });

    // View user reviews
    document.querySelectorAll('.btn-view-user-reviews').forEach(btn => {
        btn.addEventListener('click', function () {
            const username = this.dataset.username;
            window.location.href = `/admin/reviews/user/${username}`;
        });
    });
}

/* ---------- Ban Confirmation ---------- */

function initBanConfirmation() {
    document.querySelectorAll('.btn-ban-user').forEach(btn => {
        btn.addEventListener('click', function (e) {
            const username = this.dataset.username || 'this user';
            const message = `Are you sure you want to ban "${username}"?\n\n` +
                `This will:\n` +
                `• Mark their account as banned\n` +
                `• Hide all their reviews\n` +
                `• Prevent them from logging in\n\n` +
                `This action cannot be easily undone.`;

            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
}

/* ---------- Report Actions ---------- */

function initReportActions() {
    document.querySelectorAll('.report-action-form').forEach(form => {
        form.addEventListener('submit', function (e) {
            const action = this.querySelector('select[name="action"]')?.value;

            if (action === 'ban_user') {
                if (!confirm('This will BAN the reported user. Are you sure?')) {
                    e.preventDefault();
                }
            } else if (action === 'delete_review') {
                if (!confirm('This will DELETE the reported review. Are you sure?')) {
                    e.preventDefault();
                }
            }
        });
    });
}

/* ---------- Export Buttons ---------- */

function initExportButtons() {
    document.querySelectorAll('.btn-export-excel').forEach(btn => {
        btn.addEventListener('click', function () {
            this.innerHTML = '⏳ Exporting...';
            this.disabled = true;

            setTimeout(() => {
                this.innerHTML = '📥 Export to Excel';
                this.disabled = false;
            }, 3000);
        });
    });
}

/* ---------- YouTube Embed Preview ---------- */

function previewTrailer() {
    const input = document.getElementById('trailerLink');
    const preview = document.getElementById('trailerPreview');

    if (!input || !preview) return;

    let url = input.value.trim();

    // Convert to embed URL
    let embedUrl = '';
    if (url.includes('youtube.com/watch')) {
        const vid = url.split('v=')[1]?.split('&')[0];
        if (vid) embedUrl = `https://www.youtube.com/embed/${vid}`;
    } else if (url.includes('youtu.be/')) {
        const vid = url.split('youtu.be/')[1]?.split('?')[0];
        if (vid) embedUrl = `https://www.youtube.com/embed/${vid}`;
    } else if (url.includes('youtube.com/embed/')) {
        embedUrl = url;
    }

    if (embedUrl) {
        preview.innerHTML = `
            <div class="trailer-container" style="margin-top:12px;">
                <iframe src="${embedUrl}" allowfullscreen></iframe>
            </div>
        `;
        preview.style.display = 'block';
    } else {
        preview.innerHTML = '<p style="color:var(--text-muted);font-size:0.85rem;">Invalid YouTube URL</p>';
        preview.style.display = 'block';
    }
}