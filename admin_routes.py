"""
Admin Routes: Dashboard, Movie Management, Review Moderation, Analytics,
User Management, Reports.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify, send_file)
from models.movie_model import MovieModel
from models.review_model import ReviewModel
from models.user_model import UserModel
from models.report_model import ReportModel
from models.badge_model import BadgeModel
from models.poll_model import PollModel
from utils.helpers import Helpers
from utils.excel_export import ExcelExporter
from utils.badge_calculator import BadgeCalculator
from config import Config
from database import get_db_connection
import os

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """Decorator to require admin access."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            flash('Admin access required.', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page."""
    if request.method == 'POST':
        password = request.form.get('password', '').strip()

        if password == Config.ADMIN_PASSWORD:
            # First time: require email
            conn = get_db_connection()
            try:
                admin = conn.execute(
                    'SELECT * FROM admin LIMIT 1'
                ).fetchone()

                if not admin:
                    admin_email = request.form.get('admin_email', '').strip()
                    if not admin_email or not Helpers.validate_email(admin_email):
                        flash('Please enter a valid admin email.', 'error')
                        return render_template('admin/admin_base.html',
                                               first_time=True)

                    from models.user_model import UserModel as UM
                    hashed = UM.hash_password(password)
                    conn.execute(
                        'INSERT INTO admin (email, password_hash) VALUES (?, ?)',
                        (admin_email, hashed)
                    )
                    conn.commit()

                session['is_admin'] = True
                flash('Welcome to Admin Panel!', 'success')
                return redirect(url_for('admin.dashboard'))
            finally:
                conn.close()
        else:
            flash('Invalid admin password.', 'error')

    # Check if first time
    conn = get_db_connection()
    try:
        admin = conn.execute('SELECT * FROM admin LIMIT 1').fetchone()
        first_time = admin is None
    finally:
        conn.close()

    return render_template('admin/admin_base.html', first_time=first_time,
                           show_login=True)


@admin_bp.route('/logout')
def admin_logout():
    """Logout from admin panel."""
    session.pop('is_admin', None)
    flash('Logged out from Admin Panel.', 'success')
    return redirect(url_for('main.index'))


@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Admin dashboard with overview stats."""
    total_users = UserModel.get_total_user_count()
    total_movies = MovieModel.get_total_movie_count()
    total_reviews = ReviewModel.get_total_review_count()
    pending_reports = ReportModel.get_pending_reports_count()

    most_active_users = UserModel.get_most_active_users(5)
    top_reviewers = UserModel.get_top_reviewers(7)
    most_reviewed = ReviewModel.get_most_reviewed_movies(5)

    badge_holders = BadgeModel.get_current_badge_holders()
    report_stats = ReportModel.get_report_stats()

    # Website growth
    conn = get_db_connection()
    try:
        growth = conn.execute('''
            SELECT * FROM website_stats
            ORDER BY stat_date DESC LIMIT 30
        ''').fetchall()
        growth_data = [dict(g) for g in growth]
    finally:
        conn.close()

    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_movies=total_movies,
                           total_reviews=total_reviews,
                           pending_reports=pending_reports,
                           most_active_users=most_active_users,
                           top_reviewers=top_reviewers,
                           most_reviewed=most_reviewed,
                           badge_holders=badge_holders,
                           report_stats=report_stats,
                           growth_data=growth_data,
                           config=Config)


@admin_bp.route('/movies')
@admin_required
def manage_movies():
    """Manage movies list."""
    page = request.args.get('page', 1, type=int)
    movies, total = MovieModel.get_all_movies(page, 20)
    pagination = Helpers.paginate_info(total, page, 20)

    return render_template('admin/manage_movies.html',
                           movies=movies,
                           pagination=pagination,
                           config=Config)


@admin_bp.route('/movies/add', methods=['GET', 'POST'])
@admin_required
def add_movie():
    """Add a new movie."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        release_date = request.form.get('release_date', '').strip()
        release_year = request.form.get('release_year', '0').strip()
        genre = request.form.get('genre', '').strip()
        movie_type = request.form.get('movie_type', '').strip()
        language = request.form.get('language', '').strip()
        director = request.form.get('director', '').strip()
        cast_members = request.form.get('cast_members', '').strip()
        actor_names = request.form.get('actor_names', '').strip()
        actress_names = request.form.get('actress_names', '').strip()
        character_names = request.form.get('character_names', '').strip()
        trailer_link = request.form.get('trailer_link', '').strip()
        available_platforms = request.form.get('available_platforms', '').strip()
        duration_minutes = request.form.get('duration_minutes', '0').strip()
        country = request.form.get('country', '').strip()
        critics_rating = request.form.get('critics_rating', '0').strip()

        # Validate required fields
        if not all([title, description, release_date, genre, language,
                    director, cast_members, actor_names]):
            flash('Please fill in all required fields.', 'error')
            return render_template('admin/add_movie.html',
                                   form_data=request.form, config=Config)

        # Handle poster upload
        poster_filename = 'placeholder_poster.jpg'
        poster_file = request.files.get('poster')
        if poster_file and poster_file.filename:
            saved = Helpers.save_uploaded_file(poster_file, 'poster')
            if saved:
                poster_filename = saved

        # Convert YouTube link to embed format
        if trailer_link and 'youtube.com/watch' in trailer_link:
            video_id = trailer_link.split('v=')[1].split('&')[0] \
                if 'v=' in trailer_link else ''
            if video_id:
                trailer_link = f'https://www.youtube.com/embed/{video_id}'
        elif trailer_link and 'youtu.be/' in trailer_link:
            video_id = trailer_link.split('youtu.be/')[1].split('?')[0]
            if video_id:
                trailer_link = f'https://www.youtube.com/embed/{video_id}'

        movie_id = MovieModel.create_movie(
            title=title,
            description=description,
            release_date=release_date,
            release_year=int(release_year) if release_year.isdigit() else 0,
            genre=genre,
            movie_type=movie_type,
            language=language,
            director=director,
            cast_members=cast_members,
            actor_names=actor_names,
            actress_names=actress_names,
            character_names=character_names,
            poster=poster_filename,
            trailer_link=trailer_link,
            available_platforms=available_platforms,
            duration_minutes=int(duration_minutes) if duration_minutes.isdigit() else 0,
            country=country,
            critics_rating=float(critics_rating) if critics_rating else 0.0
        )

        if movie_id:
            flash(f'Movie "{title}" added successfully!', 'success')
            return redirect(url_for('admin.manage_movies'))
        else:
            flash('Failed to add movie.', 'error')

    return render_template('admin/add_movie.html',
                           form_data={}, config=Config)


@admin_bp.route('/movies/edit/<int:movie_id>', methods=['GET', 'POST'])
@admin_required
def edit_movie(movie_id):
    """Edit an existing movie."""
    movie = MovieModel.get_movie_by_id_no_view(movie_id)
    if not movie:
        flash('Movie not found.', 'error')
        return redirect(url_for('admin.manage_movies'))

    if request.method == 'POST':
        updates = {}
        fields = ['title', 'description', 'release_date', 'release_year',
                  'genre', 'movie_type', 'language', 'director',
                  'cast_members', 'actor_names', 'actress_names',
                  'character_names', 'trailer_link', 'available_platforms',
                  'duration_minutes', 'country', 'critics_rating']

        for field in fields:
            value = request.form.get(field, '').strip()
            if value:
                if field in ('release_year', 'duration_minutes'):
                    updates[field] = int(value) if value.isdigit() else 0
                elif field == 'critics_rating':
                    try:
                        updates[field] = float(value)
                    except ValueError:
                        updates[field] = 0.0
                else:
                    updates[field] = value

        # Handle poster upload
        poster_file = request.files.get('poster')
        if poster_file and poster_file.filename:
            saved = Helpers.save_uploaded_file(poster_file, 'poster')
            if saved:
                updates['poster'] = saved

        # Convert YouTube link
        if 'trailer_link' in updates:
            tl = updates['trailer_link']
            if 'youtube.com/watch' in tl and 'v=' in tl:
                vid = tl.split('v=')[1].split('&')[0]
                updates['trailer_link'] = \
                    f'https://www.youtube.com/embed/{vid}'
            elif 'youtu.be/' in tl:
                vid = tl.split('youtu.be/')[1].split('?')[0]
                updates['trailer_link'] = \
                    f'https://www.youtube.com/embed/{vid}'

        if updates:
            MovieModel.update_movie(movie_id, **updates)
            flash('Movie updated successfully!', 'success')
        else:
            flash('No changes made.', 'info')

        return redirect(url_for('admin.manage_movies'))

    return render_template('admin/edit_movie.html',
                           movie=movie, config=Config)


@admin_bp.route('/movies/delete/<int:movie_id>', methods=['POST'])
@admin_required
def delete_movie(movie_id):
    """Delete a movie."""
    movie = MovieModel.get_movie_by_id_no_view(movie_id)
    if movie:
        MovieModel.delete_movie(movie_id)
        flash(f'Movie "{movie["title"]}" deleted.', 'success')
    else:
        flash('Movie not found.', 'error')
    return redirect(url_for('admin.manage_movies'))


@admin_bp.route('/reviews')
@admin_required
def review_moderation():
    """Review moderation page."""
    view = request.args.get('view', 'all')
    page = request.args.get('page', 1, type=int)

    if view == 'pending':
        reviews, total = ReviewModel.get_pending_reviews(page, 20)
    else:
        reviews, total = ReviewModel.get_all_reviews_admin(page, 20)

    pagination = Helpers.paginate_info(total, page, 20)

    return render_template('admin/review_moderation.html',
                           reviews=reviews,
                           pagination=pagination,
                           view=view,
                           config=Config)


@admin_bp.route('/reviews/approve/<int:review_id>', methods=['POST'])
@admin_required
def approve_review(review_id):
    """Approve a review."""
    ReviewModel.approve_review(review_id)
    flash('Review approved.', 'success')
    return redirect(url_for('admin.review_moderation'))


@admin_bp.route('/reviews/reject/<int:review_id>', methods=['POST'])
@admin_required
def reject_review(review_id):
    """Reject a review."""
    reason = request.form.get('reason', 'Rejected by admin')
    ReviewModel.reject_review(review_id, reason)
    flash('Review rejected.', 'success')
    return redirect(url_for('admin.review_moderation'))


@admin_bp.route('/reviews/delete/<int:review_id>', methods=['POST'])
@admin_required
def delete_review(review_id):
    """Delete a review."""
    ReviewModel.delete_review(review_id)
    flash('Review deleted.', 'success')
    return redirect(url_for('admin.review_moderation'))


@admin_bp.route('/reviews/user/<username>')
@admin_required
def user_reviews(username):
    """View all reviews by a specific user."""
    reviews = ReviewModel.get_user_reviews_by_username(username)
    user = UserModel.get_user_by_username(username)

    return render_template('admin/all_reviews.html',
                           reviews=reviews,
                           target_user=user,
                           username=username,
                           config=Config)


@admin_bp.route('/reviews/export')
@admin_required
def export_reviews():
    """Export all reviews to Excel."""
    try:
        filepath, filename = ExcelExporter.export_all_reviews()
        return send_file(filepath, as_attachment=True,
                         download_name=filename)
    except Exception as e:
        flash(f'Export failed: {str(e)}', 'error')
        return redirect(url_for('admin.review_moderation'))


@admin_bp.route('/reviews/export/user/<username>')
@admin_required
def export_user_reviews(username):
    """Export user reviews to Excel."""
    try:
        filepath, filename = ExcelExporter.export_user_reviews(username)
        return send_file(filepath, as_attachment=True,
                         download_name=filename)
    except Exception as e:
        flash(f'Export failed: {str(e)}', 'error')
        return redirect(url_for('admin.user_reviews', username=username))


@admin_bp.route('/reports')
@admin_required
def reports():
    """View all user reports."""
    status = request.args.get('status', None)
    page = request.args.get('page', 1, type=int)

    report_list, total = ReportModel.get_all_reports(status, page, 20)
    pagination = Helpers.paginate_info(total, page, 20)
    report_stats = ReportModel.get_report_stats()

    return render_template('admin/reports.html',
                           reports=report_list,
                           pagination=pagination,
                           report_stats=report_stats,
                           current_status=status,
                           config=Config)


@admin_bp.route('/reports/<int:report_id>/action', methods=['POST'])
@admin_required
def report_action(report_id):
    """Take action on a report."""
    action = request.form.get('action', '')
    admin_note = request.form.get('admin_note', '')

    if action in ('delete_review', 'ban_user'):
        ReportModel.take_action_on_report(report_id, action, admin_note)
        flash(f'Action "{action}" taken on report.', 'success')
    elif action == 'dismiss':
        ReportModel.dismiss_report(report_id, admin_note)
        flash('Report dismissed.', 'info')
    else:
        flash('Invalid action.', 'error')

    return redirect(url_for('admin.reports'))


@admin_bp.route('/users')
@admin_required
def user_management():
    """User management page."""
    page = request.args.get('page', 1, type=int)
    search_q = request.args.get('q', '').strip()

    if search_q:
        users = UserModel.search_users(search_q)
        total = len(users)
        pagination = Helpers.paginate_info(total, 1, total or 1)
    else:
        users, total = UserModel.get_all_users(page, 20)
        pagination = Helpers.paginate_info(total, page, 20)

    return render_template('admin/user_management.html',
                           users=users,
                           pagination=pagination,
                           search_q=search_q,
                           config=Config)


@admin_bp.route('/users/ban/<int:user_id>', methods=['POST'])
@admin_required
def ban_user(user_id):
    """Ban a user."""
    UserModel.delete_user(user_id)
    flash('User has been banned.', 'success')
    return redirect(url_for('admin.user_management'))


@admin_bp.route('/analytics')
@admin_required
def analytics():
    """Analytics dashboard."""
    most_reviewed = ReviewModel.get_most_reviewed_movies(10)
    popular_actors = MovieModel.get_most_popular_actor()
    genre_popularity = MovieModel.get_genre_popularity()
    monthly_stats = ReviewModel.get_monthly_review_stats()

    best_actor = MovieModel.get_best_actor_of_month()
    best_actress = MovieModel.get_best_actress_of_month()

    # Growth data
    conn = get_db_connection()
    try:
        daily_growth = conn.execute('''
            SELECT * FROM website_stats
            ORDER BY stat_date DESC LIMIT 30
        ''').fetchall()
        daily_growth_data = [dict(d) for d in daily_growth]

        monthly_growth = conn.execute('''
            SELECT strftime('%Y-%m', stat_date) as month,
                   MAX(total_users) as users,
                   MAX(total_movies) as movies,
                   MAX(total_reviews) as reviews,
                   SUM(new_users_today) as new_users,
                   SUM(new_reviews_today) as new_reviews
            FROM website_stats
            GROUP BY month
            ORDER BY month DESC LIMIT 12
        ''').fetchall()
        monthly_growth_data = [dict(m) for m in monthly_growth]
    finally:
        conn.close()

    return render_template('admin/analytics.html',
                           most_reviewed=most_reviewed,
                           popular_actors=popular_actors,
                           genre_popularity=genre_popularity,
                           monthly_stats=monthly_stats,
                           best_actor=best_actor,
                           best_actress=best_actress,
                           daily_growth=daily_growth_data,
                           monthly_growth=monthly_growth_data,
                           config=Config)


@admin_bp.route('/analytics/export')
@admin_required
def export_analytics():
    """Export analytics to Excel."""
    try:
        filepath, filename = ExcelExporter.export_analytics()
        return send_file(filepath, as_attachment=True,
                         download_name=filename)
    except Exception as e:
        flash(f'Export failed: {str(e)}', 'error')
        return redirect(url_for('admin.analytics'))


@admin_bp.route('/badges/recalculate', methods=['POST'])
@admin_required
def recalculate_badges():
    """Force recalculate badges."""
    result = BadgeCalculator.force_recalculate()
    if result:
        flash(f'Badges recalculated. {len(result)} badges assigned.', 'success')
    else:
        flash('No badges to assign this week.', 'info')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/all-reviews')
@admin_required
def all_reviews_page():
    """Show all reviews with export option."""
    page = request.args.get('page', 1, type=int)
    reviews, total = ReviewModel.get_all_reviews_admin(page, 50)
    pagination = Helpers.paginate_info(total, page, 50)

    return render_template('admin/all_reviews.html',
                           reviews=reviews,
                           pagination=pagination,
                           target_user=None,
                           username=None,
                           config=Config)