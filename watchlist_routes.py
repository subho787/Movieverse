"""
Watchlist and Favorites Routes.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from models.watchlist_model import WatchlistModel
from utils.helpers import Helpers
from config import Config

watchlist_bp = Blueprint('watchlist', __name__)


@watchlist_bp.route('/watchlist')
def watchlist():
    """View user's watch later list."""
    if not session.get('user_id'):
        flash('Please login to view your watchlist.', 'error')
        return redirect(url_for('auth.login'))

    page = request.args.get('page', 1, type=int)
    items, total = WatchlistModel.get_user_watchlist(
        session['user_id'], 'watch_later', page, Config.ITEMS_PER_PAGE
    )
    pagination = Helpers.paginate_info(total, page, Config.ITEMS_PER_PAGE)

    return render_template('user/watchlist.html',
                           items=items,
                           pagination=pagination,
                           list_type='watch_later',
                           config=Config)


@watchlist_bp.route('/favorites')
def favorites():
    """View user's favorites list."""
    if not session.get('user_id'):
        flash('Please login to view your favorites.', 'error')
        return redirect(url_for('auth.login'))

    page = request.args.get('page', 1, type=int)
    items, total = WatchlistModel.get_user_watchlist(
        session['user_id'], 'favorite', page, Config.ITEMS_PER_PAGE
    )
    pagination = Helpers.paginate_info(total, page, Config.ITEMS_PER_PAGE)

    return render_template('user/favorites.html',
                           items=items,
                           pagination=pagination,
                           list_type='favorite',
                           config=Config)


@watchlist_bp.route('/toggle-watchlist', methods=['POST'])
def toggle_watchlist():
    """Toggle movie in watchlist (AJAX)."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    movie_id = request.json.get('movie_id')
    list_type = request.json.get('list_type', 'watch_later')

    if not movie_id:
        return jsonify({'error': 'Movie ID required'}), 400

    result = WatchlistModel.toggle_watchlist(
        session['user_id'], int(movie_id), list_type
    )

    counts = WatchlistModel.get_all_user_lists(session['user_id'])

    return jsonify({
        'status': result,
        'counts': counts
    })


@watchlist_bp.route('/remove-from-list', methods=['POST'])
def remove_from_list():
    """Remove movie from watchlist or favorites."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    movie_id = request.json.get('movie_id')
    list_type = request.json.get('list_type', 'watch_later')

    if not movie_id:
        return jsonify({'error': 'Movie ID required'}), 400

    WatchlistModel.remove_from_watchlist(
        session['user_id'], int(movie_id), list_type
    )

    return jsonify({'status': 'removed'})