"""
User Routes: Profile, Edit Profile, Activity, My Reviews.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from models.user_model import UserModel
from models.review_model import ReviewModel
from models.watchlist_model import WatchlistModel
from utils.badge_calculator import BadgeCalculator
from utils.helpers import Helpers
from config import Config

user_bp = Blueprint('user', __name__)


@user_bp.route('/profile')
@user_bp.route('/profile/<username>')
def profile(username=None):
    """User profile page."""
    if username:
        user = UserModel.get_user_by_username(username)
    elif session.get('user_id'):
        user = UserModel.get_user_by_id(session['user_id'])
    else:
        flash('Please login to view your profile.', 'error')
        return redirect(url_for('auth.login'))

    if not user:
        flash('User not found.', 'error')
        return redirect(url_for('main.index'))

    is_own_profile = session.get('user_id') == user['id']

    # Get user reviews
    reviews = UserModel.get_user_reviews(user['id'])

    # Get watchlist counts
    list_counts = WatchlistModel.get_all_user_lists(user['id'])

    # Get genre preference
    genre_prefs = UserModel.get_user_genre_preference(user['id'])

    # Get favorite actor
    fav_actor = UserModel.get_user_favorite_actor(user['id'])

    # Get badge info
    badge_info = BadgeCalculator.get_user_badge_info(user['id'])

    # Get activity summary
    weekly_activity = UserModel.get_user_activity(user['id'], 'weekly')
    monthly_activity = UserModel.get_user_activity(user['id'], 'monthly')

    return render_template('user/profile.html',
                           user=user,
                           is_own_profile=is_own_profile,
                           reviews=reviews,
                           list_counts=list_counts,
                           genre_prefs=genre_prefs,
                           fav_actor=fav_actor,
                           badge_info=badge_info,
                           weekly_activity=weekly_activity,
                           monthly_activity=monthly_activity,
                           config=Config)


@user_bp.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    """Edit user profile."""
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))

    user = UserModel.get_user_by_id(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', user['full_name']).strip()
        gender = request.form.get('gender', user['gender']).strip()
        age = request.form.get('age', user['age'])
        bio = request.form.get('bio', '').strip()
        website_language = request.form.get('website_language',
                                             user['website_language'])
        preferred_movie_languages = request.form.get(
            'preferred_movie_languages',
            user['preferred_movie_languages']
        )
        preferred_genres = request.form.get('preferred_genres',
                                             user['preferred_genres'])
        favorite_actors = request.form.get('favorite_actors',
                                            user['favorite_actors'])

        # Validate age
        try:
            age = int(age)
            if age < 13 or age > 120:
                flash('Age must be between 13 and 120.', 'error')
                return render_template('user/edit_profile.html',
                                       user=user, config=Config)
        except ValueError:
            flash('Invalid age.', 'error')
            return render_template('user/edit_profile.html',
                                   user=user, config=Config)

        # Handle avatar upload
        avatar_file = request.files.get('avatar')
        if avatar_file and avatar_file.filename:
            avatar_filename = Helpers.save_uploaded_file(avatar_file, 'avatar')
            if avatar_filename:
                UserModel.update_avatar(session['user_id'], avatar_filename)
                session['avatar'] = avatar_filename
            else:
                flash('Invalid image format. Only JPG/JPEG allowed.', 'error')

        UserModel.update_profile(
            session['user_id'],
            full_name=full_name,
            gender=gender,
            age=age,
            bio=bio,
            website_language=website_language,
            preferred_movie_languages=preferred_movie_languages,
            preferred_genres=preferred_genres,
            favorite_actors=favorite_actors
        )

        session['full_name'] = full_name
        session['website_language'] = website_language

        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user.profile'))

    return render_template('user/edit_profile.html',
                           user=user, config=Config)


@user_bp.route('/profile/change-password', methods=['POST'])
def change_password():
    """Change user password."""
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))

    current_password = request.form.get('current_password', '').strip()
    new_password = request.form.get('new_password', '').strip()
    confirm_password = request.form.get('confirm_password', '').strip()

    user = UserModel.get_user_by_id(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('auth.login'))

    # Verify current password
    if not UserModel.verify_password(user['password_hash'], current_password):
        flash('Current password is incorrect.', 'error')
        return redirect(url_for('user.edit_profile'))

    if new_password != confirm_password:
        flash('New passwords do not match.', 'error')
        return redirect(url_for('user.edit_profile'))

    is_valid, issues = Helpers.validate_password(new_password)
    if not is_valid:
        for issue in issues:
            flash(f'Password: {issue}', 'error')
        return redirect(url_for('user.edit_profile'))

    UserModel.update_password(session['user_id'], new_password)
    flash('Password changed successfully!', 'success')
    return redirect(url_for('user.edit_profile'))


@user_bp.route('/my-reviews')
def my_reviews():
    """View user's own reviews."""
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))

    reviews = UserModel.get_user_reviews(session['user_id'])

    return render_template('user/my_reviews.html',
                           reviews=reviews,
                           config=Config)


@user_bp.route('/activity')
def activity():
    """View user activity page."""
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))

    user = UserModel.get_user_by_id(session['user_id'])
    period = request.args.get('period', 'weekly')

    activity_data = UserModel.get_user_activity(session['user_id'], period)
    genre_prefs = UserModel.get_user_genre_preference(session['user_id'])
    fav_actor = UserModel.get_user_favorite_actor(session['user_id'])
    reviews = UserModel.get_user_reviews(session['user_id'])

    return render_template('user/activity.html',
                           user=user,
                           activity_data=activity_data,
                           genre_prefs=genre_prefs,
                           fav_actor=fav_actor,
                           reviews=reviews,
                           period=period,
                           config=Config)