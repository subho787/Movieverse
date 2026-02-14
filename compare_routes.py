"""
Compare Routes: Compare 2-4 movies side by side.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, jsonify)
from models.movie_model import MovieModel
from models.review_model import ReviewModel
from config import Config

compare_bp = Blueprint('compare', __name__)


@compare_bp.route('/compare', methods=['GET', 'POST'])
def compare_movies():
    """Compare movies page."""
    all_movies = MovieModel.get_all_movies_for_comparison()

    if request.method == 'POST':
        movie_ids = request.form.getlist('movie_ids')
        if len(movie_ids) < 2:
            flash('Please select at least 2 movies to compare.', 'error')
            return render_template('movies/compare.html',
                                   all_movies=all_movies,
                                   comparison=None,
                                   config=Config)

        if len(movie_ids) > 4:
            flash('Maximum 4 movies can be compared.', 'error')
            movie_ids = movie_ids[:4]

        movie_ids = [int(mid) for mid in movie_ids]
        return redirect(url_for('compare.compare_results',
                                ids=','.join(str(i) for i in movie_ids)))

    # Check if IDs in URL
    ids_param = request.args.get('ids', '')
    if ids_param:
        try:
            movie_ids = [int(i) for i in ids_param.split(',')]
            if 2 <= len(movie_ids) <= 4:
                return redirect(url_for('compare.compare_results',
                                        ids=ids_param))
        except ValueError:
            pass

    return render_template('movies/compare.html',
                           all_movies=all_movies,
                           comparison=None,
                           config=Config)


@compare_bp.route('/compare/<ids>')
def compare_results(ids):
    """Show comparison results."""
    try:
        movie_ids = [int(i) for i in ids.split(',')]
    except ValueError:
        flash('Invalid movie selection.', 'error')
        return redirect(url_for('compare.compare_movies'))

    if len(movie_ids) < 2 or len(movie_ids) > 4:
        flash('Please select 2-4 movies to compare.', 'error')
        return redirect(url_for('compare.compare_movies'))

    movies = MovieModel.get_movies_for_compare(movie_ids)

    if len(movies) < 2:
        flash('Some movies not found.', 'error')
        return redirect(url_for('compare.compare_movies'))

    # Build comparison data
    comparison = {
        'movies': [],
        'categories': [
            'Overall Rating', 'Story', 'Acting', 'Direction',
            'Music', 'Review Count', 'View Count'
        ]
    }

    from database import get_db_connection
    conn = get_db_connection()
    try:
        for movie in movies:
            # Get detailed review stats
            review_stats = conn.execute('''
                SELECT
                    AVG(rating_story) as avg_story,
                    AVG(rating_acting) as avg_acting,
                    AVG(rating_direction) as avg_direction,
                    AVG(rating_music) as avg_music,
                    AVG(rating_overall) as avg_overall,
                    COUNT(*) as review_count
                FROM reviews
                WHERE movie_id = ? AND is_approved = 1
            ''', (movie['id'],)).fetchone()

            # Most popular actor in this movie
            popular_actor = 'N/A'
            if movie['actor_names']:
                actors = [a.strip()
                          for a in movie['actor_names'].split(',')]
                if actors:
                    popular_actor = actors[0]

            # Genre info
            genres = movie['genre'].split(',') if movie['genre'] else []

            comparison['movies'].append({
                'id': movie['id'],
                'title': movie['title'],
                'poster': movie['poster'],
                'overall_rating': round(
                    review_stats['avg_overall'] or 0, 1
                ),
                'story_rating': round(
                    review_stats['avg_story'] or 0, 1
                ),
                'acting_rating': round(
                    review_stats['avg_acting'] or 0, 1
                ),
                'direction_rating': round(
                    review_stats['avg_direction'] or 0, 1
                ),
                'music_rating': round(
                    review_stats['avg_music'] or 0, 1
                ),
                'review_count': review_stats['review_count'] or 0,
                'view_count': movie['view_count'] or 0,
                'popular_actor': popular_actor,
                'genres': [g.strip() for g in genres],
                'language': movie['language'],
                'director': movie['director'],
                'release_year': movie['release_year'],
                'critics_rating': movie['critics_rating'] or 0
            })
    finally:
        conn.close()

    all_movies = MovieModel.get_all_movies_for_comparison()

    return render_template('movies/compare.html',
                           all_movies=all_movies,
                           comparison=comparison,
                           config=Config)


@compare_bp.route('/api/compare-data', methods=['POST'])
def compare_data_api():
    """API endpoint for comparison data (AJAX)."""
    movie_ids = request.json.get('movie_ids', [])

    if len(movie_ids) < 2 or len(movie_ids) > 4:
        return jsonify({'error': 'Select 2-4 movies'}), 400

    movies = MovieModel.get_movies_for_compare(
        [int(i) for i in movie_ids]
    )

    comparison_data = []
    from database import get_db_connection
    conn = get_db_connection()
    try:
        for movie in movies:
            stats = conn.execute('''
                SELECT
                    AVG(rating_story) as story,
                    AVG(rating_acting) as acting,
                    AVG(rating_direction) as direction,
                    AVG(rating_music) as music,
                    AVG(rating_overall) as overall,
                    COUNT(*) as reviews
                FROM reviews
                WHERE movie_id = ? AND is_approved = 1
            ''', (movie['id'],)).fetchone()

            comparison_data.append({
                'id': movie['id'],
                'title': movie['title'],
                'poster': movie['poster'],
                'ratings': {
                    'story': round(stats['story'] or 0, 1),
                    'acting': round(stats['acting'] or 0, 1),
                    'direction': round(stats['direction'] or 0, 1),
                    'music': round(stats['music'] or 0, 1),
                    'overall': round(stats['overall'] or 0, 1),
                },
                'review_count': stats['reviews'] or 0,
                'view_count': movie['view_count'] or 0,
                'critics_rating': movie['critics_rating'] or 0
            })
    finally:
        conn.close()

    return jsonify({'movies': comparison_data})