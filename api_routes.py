"""
API Routes: General AJAX endpoints for frontend interactions.
"""

from flask import Blueprint, jsonify, request, session
from models.movie_model import MovieModel
from models.review_model import ReviewModel
from models.user_model import UserModel
from models.badge_model import BadgeModel
from models.poll_model import PollModel
from utils.badge_calculator import BadgeCalculator
from utils.sentiment import SentimentAnalyzer
from utils.helpers import Helpers
from config import Config
import json
import os

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/translations')
def get_translations():
    """Get translations for current language."""
    lang = session.get('website_language', 'English')
    translations_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'data', 'translations.json'
    )
    try:
        with open(translations_path, 'r', encoding='utf-8') as f:
            all_trans = json.load(f)
        return jsonify(all_trans.get(lang, all_trans.get('English', {})))
    except FileNotFoundError:
        return jsonify({})


@api_bp.route('/check-login')
def check_login():
    """Check if user is logged in."""
    if session.get('user_id'):
        return jsonify({
            'logged_in': True,
            'user_id': session['user_id'],
            'username': session.get('username'),
            'full_name': session.get('full_name'),
            'avatar': session.get('avatar'),
            'badge_type': session.get('badge_type', 'none')
        })
    return jsonify({'logged_in': False})


@api_bp.route('/homepage-data')
def homepage_data():
    """Get all homepage data."""
    trending = MovieModel.get_trending_movies(7)
    most_reviewed = ReviewModel.get_most_reviewed_movies(10)
    highest_rated = MovieModel.get_highest_rated_this_month(10)
    most_viewed = MovieModel.get_most_viewed(10)
    movie_of_week = MovieModel.get_movie_of_the_week()
    best_actor = MovieModel.get_best_actor_of_month()
    best_actress = MovieModel.get_best_actress_of_month()

    # Get recommended if logged in
    recommended = []
    if session.get('user_id'):
        from utils.recommendation import RecommendationEngine
        recommended = RecommendationEngine.get_recommendations(
            session['user_id'], 10
        )

    # Get active poll
    poll = PollModel.get_active_poll()
    user_voted = None
    if session.get('user_id') and poll:
        user_voted = PollModel.has_user_voted(
            poll['id'], session['user_id']
        )

    # Badge holders
    badge_holders = BadgeModel.get_current_badge_holders()

    # Stats
    total_users = UserModel.get_total_user_count()
    total_movies = MovieModel.get_total_movie_count()
    total_reviews = ReviewModel.get_total_review_count()

    return jsonify({
        'trending': trending,
        'most_reviewed': most_reviewed,
        'highest_rated': highest_rated,
        'most_viewed': most_viewed,
        'movie_of_week': movie_of_week,
        'best_actor': best_actor,
        'best_actress': best_actress,
        'recommended': recommended,
        'poll': poll,
        'user_voted': user_voted,
        'badge_holders': badge_holders,
        'stats': {
            'total_users': total_users,
            'total_movies': total_movies,
            'total_reviews': total_reviews
        }
    })


@api_bp.route('/leaderboard')
def leaderboard():
    """Get leaderboard data."""
    leaderboard_data = BadgeModel.get_leaderboard_with_weekly_counts(
        Config.LEADERBOARD_LIMIT
    )

    badge_info = None
    user_rank = None
    if session.get('user_id'):
        badge_info = BadgeCalculator.get_user_badge_info(session['user_id'])
        for i, entry in enumerate(leaderboard_data):
            if entry['id'] == session['user_id']:
                user_rank = i + 1
                break

    time_until = BadgeCalculator.get_time_until_next_calculation()

    return jsonify({
        'leaderboard': leaderboard_data,
        'user_badge_info': badge_info,
        'user_rank': user_rank,
        'time_until_next': time_until,
        'badge_holders': BadgeModel.get_current_badge_holders()
    })


@api_bp.route('/movie/<int:movie_id>/character-votes')
def character_votes(movie_id):
    """Get character vote data for a movie."""
    votes = MovieModel.get_character_votes(movie_id)
    return jsonify({'votes': votes, 'movie_id': movie_id})


@api_bp.route('/movie/<int:movie_id>/similar')
def similar_movies(movie_id):
    """Get similar movies."""
    from utils.recommendation import RecommendationEngine
    similar = RecommendationEngine.get_similar_movies(movie_id, 6)
    return jsonify({'movies': similar})


@api_bp.route('/movies/all-minimal')
def all_movies_minimal():
    """Get minimal movie data for selectors."""
    movies = MovieModel.get_all_movies_for_comparison()
    return jsonify({'movies': movies})


@api_bp.route('/user/badge-info')
def user_badge_info():
    """Get current user's badge info."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    info = BadgeCalculator.get_user_badge_info(session['user_id'])
    return jsonify(info)


@api_bp.route('/review/sentiment-preview', methods=['POST'])
def sentiment_preview():
    """Preview sentiment of review text."""
    text = request.json.get('text', '')
    rating = request.json.get('rating')

    if rating:
        rating = float(rating)

    sentiment, confidence = SentimentAnalyzer.analyze(text, rating)
    emoji = SentimentAnalyzer.get_emoji(sentiment)

    return jsonify({
        'sentiment': sentiment,
        'confidence': confidence,
        'emoji': emoji
    })


@api_bp.route('/notifications')
def get_notifications():
    """Get user notifications."""
    if not session.get('user_id'):
        return jsonify({'notifications': []})

    from database import get_db_connection
    conn = get_db_connection()
    try:
        notifications = conn.execute('''
            SELECT * FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 20
        ''', (session['user_id'],)).fetchall()

        unread_count = conn.execute('''
            SELECT COUNT(*) FROM notifications
            WHERE user_id = ? AND is_read = 0
        ''', (session['user_id'],)).fetchone()[0]

        return jsonify({
            'notifications': [dict(n) for n in notifications],
            'unread_count': unread_count
        })
    finally:
        conn.close()


@api_bp.route('/notifications/read', methods=['POST'])
def mark_notifications_read():
    """Mark notifications as read."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    from database import get_db_connection
    conn = get_db_connection()
    try:
        conn.execute('''
            UPDATE notifications SET is_read = 1
            WHERE user_id = ?
        ''', (session['user_id'],))
        conn.commit()
        return jsonify({'status': 'ok'})
    finally:
        conn.close()


@api_bp.route('/set-language', methods=['POST'])
def set_language():
    """Set website language preference."""
    language = request.json.get('language', 'English')
    if language in Config.LANGUAGES:
        session['website_language'] = language
        if session.get('user_id'):
            UserModel.update_profile(
                session['user_id'], website_language=language
            )
        return jsonify({'status': 'ok', 'language': language})
    return jsonify({'error': 'Invalid language'}), 400


@api_bp.route('/set-theme', methods=['POST'])
def set_theme():
    """Set dark/light theme preference."""
    theme = request.json.get('theme', 'dark')
    session['theme'] = theme
    return jsonify({'status': 'ok', 'theme': theme})


@api_bp.route('/movies/filter-options')
def filter_options():
    """Get all available filter options."""
    from database import get_db_connection
    conn = get_db_connection()
    try:
        genres = conn.execute(
            'SELECT DISTINCT genre FROM movies ORDER BY genre'
        ).fetchall()
        languages = conn.execute(
            'SELECT DISTINCT language FROM movies ORDER BY language'
        ).fetchall()
        years = conn.execute(
            'SELECT DISTINCT release_year FROM movies ORDER BY release_year DESC'
        ).fetchall()
        types = conn.execute(
            'SELECT DISTINCT movie_type FROM movies ORDER BY movie_type'
        ).fetchall()

        all_genres = set()
        for g in genres:
            for part in g['genre'].split(','):
                part = part.strip()
                if part:
                    all_genres.add(part)

        return jsonify({
            'genres': sorted(list(all_genres)),
            'languages': [l['language'] for l in languages],
            'years': [y['release_year'] for y in years],
            'types': [t['movie_type'] for t in types if t['movie_type']]
        })
    finally:
        conn.close()


@api_bp.route('/password-strength', methods=['POST'])
def check_password_strength():
    """Check password strength (AJAX)."""
    password = request.json.get('password', '')
    score, label, color = Helpers.get_password_strength(password)
    is_valid, issues = Helpers.validate_password(password)

    return jsonify({
        'score': score,
        'label': label,
        'color': color,
        'is_valid': is_valid,
        'issues': issues
    })