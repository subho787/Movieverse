"""
Movie Routes: Listing, Detail, Search, Filter.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from models.movie_model import MovieModel
from models.review_model import ReviewModel
from models.watchlist_model import WatchlistModel
from utils.recommendation import RecommendationEngine
from utils.helpers import Helpers
from config import Config

movie_bp = Blueprint('movies', __name__)


@movie_bp.route('/movies')
def movie_list():
    """Show all movies with pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = Config.ITEMS_PER_PAGE

    movies, total = MovieModel.get_all_movies(page, per_page)
    pagination = Helpers.paginate_info(total, page, per_page)

    return render_template('movies/movie_list.html',
                           movies=movies,
                           pagination=pagination,
                           config=Config)


@movie_bp.route('/movie/<int:movie_id>')
def movie_detail(movie_id):
    """Show single movie detail with reviews."""
    movie = MovieModel.get_movie_by_id(movie_id)
    if not movie:
        flash('Movie not found.', 'error')
        return redirect(url_for('movies.movie_list'))

    # Get reviews
    sort_by = request.args.get('sort', 'recent')
    review_page = request.args.get('review_page', 1, type=int)
    reviews, review_total = ReviewModel.get_movie_reviews(
        movie_id, sort_by=sort_by, page=review_page, per_page=10
    )
    review_pagination = Helpers.paginate_info(review_total, review_page, 10)

    # Character votes
    character_votes = MovieModel.get_character_votes(movie_id)

    # Similar movies
    similar_movies = RecommendationEngine.get_similar_movies(movie_id, 6)

    # Check user interactions
    user_review = None
    in_watchlist = False
    in_favorites = False
    user_votes = {}

    if session.get('user_id'):
        user_review = ReviewModel.get_user_review_for_movie(
            session['user_id'], movie_id
        )
        in_watchlist = WatchlistModel.is_in_watchlist(
            session['user_id'], movie_id, 'watch_later'
        )
        in_favorites = WatchlistModel.is_in_watchlist(
            session['user_id'], movie_id, 'favorite'
        )
        # Get user votes on reviews
        for review in reviews:
            vote = ReviewModel.get_user_vote(review['id'], session['user_id'])
            user_votes[review['id']] = vote

    # Parse movie data
    characters = []
    if movie.get('character_names'):
        characters = [c.strip() for c in movie['character_names'].split(',')
                      if c.strip()]

    actors = []
    if movie.get('actor_names'):
        actors = [a.strip() for a in movie['actor_names'].split(',')
                  if a.strip()]

    actresses = []
    if movie.get('actress_names'):
        actresses = [a.strip() for a in movie['actress_names'].split(',')
                     if a.strip()]

    platforms = []
    if movie.get('available_platforms'):
        platforms = [p.strip()
                     for p in movie['available_platforms'].split(',')
                     if p.strip()]

    genres = []
    if movie.get('genre'):
        genres = [g.strip() for g in movie['genre'].split(',') if g.strip()]

    return render_template('movies/movie_detail.html',
                           movie=movie,
                           reviews=reviews,
                           review_pagination=review_pagination,
                           character_votes=character_votes,
                           similar_movies=similar_movies,
                           user_review=user_review,
                           in_watchlist=in_watchlist,
                           in_favorites=in_favorites,
                           user_votes=user_votes,
                           characters=characters,
                           actors=actors,
                           actresses=actresses,
                           platforms=platforms,
                           genres=genres,
                           sort_by=sort_by,
                           config=Config)


@movie_bp.route('/search')
def search():
    """Search movies by name, actor, or director."""
    query = request.args.get('q', '').strip()
    search_type = request.args.get('type', 'movie')

    if not query:
        return render_template('movies/search_results.html',
                               results=[],
                               query='',
                               search_type=search_type,
                               trending=[],
                               recommended=[],
                               config=Config)

    # Check for admin trigger
    if query.lower() == Config.ADMIN_SEARCH_TRIGGER.lower():
        return render_template('movies/search_results.html',
                               results=[],
                               query=query,
                               search_type=search_type,
                               show_admin_trigger=True,
                               trending=[],
                               recommended=[],
                               config=Config)

    results = []
    if search_type == 'actor':
        results = MovieModel.search_by_actor(query)
    elif search_type == 'director':
        results = MovieModel.search_by_director(query)
    else:
        results = MovieModel.search_movies(query)

    # Get trending and recommended
    trending = MovieModel.get_trending_movies(10)

    recommended = []
    if session.get('user_id'):
        recommended = RecommendationEngine.get_recommendations(
            session['user_id'], 10
        )

    return render_template('movies/search_results.html',
                           results=results,
                           query=query,
                           search_type=search_type,
                           trending=trending,
                           recommended=recommended,
                           show_admin_trigger=False,
                           config=Config)


@movie_bp.route('/filter')
def filter_movies():
    """Filter movies by genre, language, year, rating."""
    genre = request.args.get('genre', '')
    language = request.args.get('language', '')
    year = request.args.get('year', '')
    min_rating = request.args.get('min_rating', '')
    movie_type = request.args.get('movie_type', '')
    page = request.args.get('page', 1, type=int)

    movies, total = MovieModel.filter_movies(
        genre=genre if genre else None,
        language=language if language else None,
        year=year if year else None,
        min_rating=min_rating if min_rating else None,
        movie_type=movie_type if movie_type else None,
        page=page,
        per_page=Config.ITEMS_PER_PAGE
    )

    pagination = Helpers.paginate_info(total, page, Config.ITEMS_PER_PAGE)

    return render_template('movies/movie_list.html',
                           movies=movies,
                           pagination=pagination,
                           active_filters={
                               'genre': genre,
                               'language': language,
                               'year': year,
                               'min_rating': min_rating,
                               'movie_type': movie_type
                           },
                           config=Config)


@movie_bp.route('/movie/<int:movie_id>/vote-character', methods=['POST'])
def vote_character(movie_id):
    """Vote for favorite character in a movie."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    character_name = request.json.get('character_name', '').strip()
    if not character_name:
        return jsonify({'error': 'Character name required'}), 400

    result = MovieModel.vote_character(
        movie_id, session['user_id'], character_name
    )

    if result:
        votes = MovieModel.get_character_votes(movie_id)
        return jsonify({'success': True, 'votes': votes})

    return jsonify({'error': 'Failed to vote'}), 400


@movie_bp.route('/api/movies/search-autocomplete')
def search_autocomplete():
    """AJAX autocomplete for movie search."""
    query = request.args.get('q', '').strip()
    if len(query) < 2:
        return jsonify([])

    movies = MovieModel.search_movies(query)[:8]
    actors_movies = MovieModel.search_by_actor(query)[:4]
    director_movies = MovieModel.search_by_director(query)[:4]

    results = []
    seen_ids = set()

    for m in movies:
        if m['id'] not in seen_ids:
            results.append({
                'id': m['id'],
                'title': m['title'],
                'poster': m['poster'],
                'type': 'movie',
                'year': m['release_year']
            })
            seen_ids.add(m['id'])

    # Add actor results
    actor_names = set()
    for m in actors_movies:
        if m['actor_names']:
            for a in m['actor_names'].split(','):
                a = a.strip()
                if query.lower() in a.lower() and a not in actor_names:
                    actor_names.add(a)
                    results.append({
                        'id': 0,
                        'title': a,
                        'poster': '',
                        'type': 'actor',
                        'year': ''
                    })

    # Add director results
    director_names = set()
    for m in director_movies:
        d = m['director'].strip()
        if query.lower() in d.lower() and d not in director_names:
            director_names.add(d)
            results.append({
                'id': 0,
                'title': d,
                'poster': '',
                'type': 'director',
                'year': ''
            })

    return jsonify(results[:12])