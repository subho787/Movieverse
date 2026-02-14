"""
Analytics Routes: Charts data endpoints for frontend.
"""

from flask import Blueprint, jsonify, session
from models.movie_model import MovieModel
from models.review_model import ReviewModel
from models.user_model import UserModel
from models.badge_model import BadgeModel
from database import get_db_connection
from config import Config

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


@analytics_bp.route('/monthly-reviews')
def monthly_reviews():
    """Get monthly review data for charts."""
    stats = ReviewModel.get_monthly_review_stats()
    labels = [s['month'] for s in reversed(stats)]
    data = [s['review_count'] for s in reversed(stats)]

    return jsonify({
        'labels': labels,
        'data': data,
        'title': 'Monthly Review Count'
    })


@analytics_bp.route('/genre-popularity')
def genre_popularity():
    """Get genre popularity data for charts."""
    genres = MovieModel.get_genre_popularity()
    labels = [g['genre'] for g in genres]
    data = [g['movie_count'] for g in genres]
    ratings = [round(g['avg_rating'] or 0, 1) for g in genres]

    return jsonify({
        'labels': labels,
        'movie_counts': data,
        'avg_ratings': ratings,
        'title': 'Genre Popularity'
    })


@analytics_bp.route('/website-growth')
def website_growth():
    """Get website growth data for charts."""
    conn = get_db_connection()
    try:
        daily = conn.execute('''
            SELECT stat_date, total_users, total_movies,
                   total_reviews, new_users_today, new_reviews_today
            FROM website_stats
            ORDER BY stat_date ASC
            LIMIT 30
        ''').fetchall()

        labels = [d['stat_date'] for d in daily]
        users = [d['total_users'] for d in daily]
        movies = [d['total_movies'] for d in daily]
        reviews = [d['total_reviews'] for d in daily]
        new_users = [d['new_users_today'] for d in daily]
        new_reviews = [d['new_reviews_today'] for d in daily]

        return jsonify({
            'labels': labels,
            'users': users,
            'movies': movies,
            'reviews': reviews,
            'new_users': new_users,
            'new_reviews': new_reviews,
            'title': 'Website Growth'
        })
    finally:
        conn.close()


@analytics_bp.route('/monthly-growth')
def monthly_growth():
    """Get monthly growth data."""
    conn = get_db_connection()
    try:
        monthly = conn.execute('''
            SELECT strftime('%Y-%m', stat_date) as month,
                   MAX(total_users) as users,
                   MAX(total_movies) as movies,
                   MAX(total_reviews) as reviews,
                   SUM(new_users_today) as new_users,
                   SUM(new_reviews_today) as new_reviews
            FROM website_stats
            GROUP BY month
            ORDER BY month ASC
            LIMIT 12
        ''').fetchall()

        labels = [m['month'] for m in monthly]
        users = [m['users'] for m in monthly]
        reviews = [m['reviews'] for m in monthly]
        new_users = [m['new_users'] for m in monthly]

        return jsonify({
            'labels': labels,
            'users': users,
            'reviews': reviews,
            'new_users': new_users,
            'title': 'Monthly Growth'
        })
    finally:
        conn.close()


@analytics_bp.route('/leaderboard')
def leaderboard_data():
    """Get leaderboard data."""
    leaderboard = BadgeModel.get_leaderboard_with_weekly_counts(
        Config.LEADERBOARD_LIMIT
    )

    return jsonify({
        'leaderboard': leaderboard,
        'total': len(leaderboard)
    })


@analytics_bp.route('/trending')
def trending_data():
    """Get trending movies data."""
    trending = MovieModel.get_trending_movies(10)
    return jsonify({'movies': trending})


@analytics_bp.route('/user-activity')
def user_activity_data():
    """Get current user's activity data for charts."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    genre_prefs = UserModel.get_user_genre_preference(session['user_id'])
    weekly = UserModel.get_user_activity(session['user_id'], 'weekly')
    monthly = UserModel.get_user_activity(session['user_id'], 'monthly')

    return jsonify({
        'genre_prefs': genre_prefs,
        'weekly': {
            'review_count': weekly['review_stats'].get('total_reviews', 0),
            'avg_rating': round(
                weekly['review_stats'].get('avg_rating', 0) or 0, 1
            ),
            'genres': weekly['genre_stats']
        },
        'monthly': {
            'review_count': monthly['review_stats'].get('total_reviews', 0),
            'avg_rating': round(
                monthly['review_stats'].get('avg_rating', 0) or 0, 1
            ),
            'genres': monthly['genre_stats']
        }
    })


@analytics_bp.route('/movie/<int:movie_id>/stats')
def movie_stats(movie_id):
    """Get detailed movie stats for charts."""
    conn = get_db_connection()
    try:
        # Rating distribution
        distribution = conn.execute('''
            SELECT
                CAST(rating_overall AS INTEGER) as rating,
                COUNT(*) as count
            FROM reviews
            WHERE movie_id = ? AND is_approved = 1
            GROUP BY CAST(rating_overall AS INTEGER)
            ORDER BY rating
        ''', (movie_id,)).fetchall()

        # Sentiment breakdown
        sentiments = conn.execute('''
            SELECT sentiment, COUNT(*) as count
            FROM reviews
            WHERE movie_id = ? AND is_approved = 1
            GROUP BY sentiment
        ''', (movie_id,)).fetchall()

        # Monthly review trend for this movie
        monthly = conn.execute('''
            SELECT strftime('%Y-%m', created_at) as month,
                   COUNT(*) as count,
                   AVG(rating_overall) as avg_rating
            FROM reviews
            WHERE movie_id = ? AND is_approved = 1
            GROUP BY month
            ORDER BY month
        ''', (movie_id,)).fetchall()

        return jsonify({
            'rating_distribution': {
                'labels': [str(d['rating']) for d in distribution],
                'data': [d['count'] for d in distribution]
            },
            'sentiments': {
                'labels': [s['sentiment'] for s in sentiments],
                'data': [s['count'] for s in sentiments]
            },
            'monthly_trend': {
                'labels': [m['month'] for m in monthly],
                'counts': [m['count'] for m in monthly],
                'ratings': [round(m['avg_rating'], 1) for m in monthly]
            }
        })
    finally:
        conn.close()


@analytics_bp.route('/homepage-stats')
def homepage_stats():
    """Get homepage statistics."""
    total_users = UserModel.get_total_user_count()
    total_movies = MovieModel.get_total_movie_count()
    total_reviews = ReviewModel.get_total_review_count()

    return jsonify({
        'total_users': total_users,
        'total_movies': total_movies,
        'total_reviews': total_reviews
    })