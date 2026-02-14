"""
Poll Routes: View polls, vote, results.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from models.poll_model import PollModel
from config import Config

poll_bp = Blueprint('polls', __name__)


@poll_bp.route('/poll')
def active_poll():
    """View the currently active poll."""
    poll = PollModel.get_active_poll()

    user_voted_option = None
    if session.get('user_id') and poll:
        user_voted_option = PollModel.has_user_voted(
            poll['id'], session['user_id']
        )

    return render_template('components/poll_widget.html',
                           poll=poll,
                           user_voted_option=user_voted_option,
                           config=Config)


@poll_bp.route('/poll/vote', methods=['POST'])
def vote():
    """Vote on a poll (AJAX)."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    poll_id = request.json.get('poll_id')
    option_id = request.json.get('option_id')

    if not poll_id or not option_id:
        return jsonify({'error': 'Invalid vote data'}), 400

    result = PollModel.vote_poll(
        int(poll_id), int(option_id), session['user_id']
    )

    if result == 'voted':
        poll_results = PollModel.get_poll_results(int(poll_id))
        return jsonify({
            'status': 'voted',
            'results': poll_results
        })
    elif result == 'already_voted':
        return jsonify({'error': 'You already voted'}), 400

    return jsonify({'error': 'Failed to vote'}), 400


@poll_bp.route('/poll/results/<int:poll_id>')
def poll_results(poll_id):
    """View poll results."""
    results = PollModel.get_poll_results(poll_id)
    if not results:
        flash('Poll not found.', 'error')
        return redirect(url_for('main.index'))

    return jsonify(results)


@poll_bp.route('/api/poll/active')
def get_active_poll_api():
    """Get active poll data (AJAX)."""
    poll = PollModel.get_active_poll()
    if not poll:
        return jsonify({'poll': None})

    user_voted = None
    if session.get('user_id'):
        user_voted = PollModel.has_user_voted(
            poll['id'], session['user_id']
        )

    return jsonify({
        'poll': poll,
        'user_voted_option': user_voted
    })