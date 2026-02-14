"""
Review Routes: Submit, Edit, Like/Dislike, Report.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from models.review_model import ReviewModel
from models.movie_model import MovieModel
from models.report_model import ReportModel
from utils.sentiment import SentimentAnalyzer
from utils.profanity_filter import ProfanityFilter
from utils.helpers import Helpers
from config import Config

review_bp = Blueprint('reviews', __name__)


@review_bp.route('/movie/<int:movie_id>/review', methods=['POST'])
def submit_review(movie_id):
    """Submit a new review for a movie."""
    if not session.get('user_id'):
        flash('Please login to submit a review.', 'error')
        return redirect(url_for('auth.login',
                                next=url_for('movies.movie_detail',
                                             movie_id=movie_id)))

    # Check if already reviewed
    existing = ReviewModel.get_user_review_for_movie(
        session['user_id'], movie_id
    )
    if existing:
        flash('You have already reviewed this movie.', 'warning')
        return redirect(url_for('movies.movie_detail', movie_id=movie_id))

    # Get form data
    rating_story = float(request.form.get('rating_story', 0))
    rating_acting = float(request.form.get('rating_acting', 0))
    rating_direction = float(request.form.get('rating_direction', 0))
    rating_music = float(request.form.get('rating_music', 0))
    rating_overall = float(request.form.get('rating_overall', 0))
    review_text = request.form.get('review_text', '').strip()
    favorite_character = request.form.get('favorite_character', '').strip()

    # Validate ratings
    for rating in [rating_story, rating_acting, rating_direction,
                   rating_music, rating_overall]:
        if rating < 0 or rating > 5:
            flash('Invalid rating value.', 'error')
            return redirect(url_for('movies.movie_detail',
                                     movie_id=movie_id))

    if rating_overall == 0:
        flash('Please provide an overall rating.', 'error')
        return redirect(url_for('movies.movie_detail', movie_id=movie_id))

    # Check profanity
    profanity_filter = ProfanityFilter.get_instance()
    is_acceptable, rejection_reason = profanity_filter.is_review_acceptable(
        review_text
    )

    is_approved = 1
    is_rejected = 0
    rej_reason = ''

    if not is_acceptable:
        is_approved = 0
        is_rejected = 1
        rej_reason = rejection_reason

    # Analyze sentiment
    sentiment, confidence = SentimentAnalyzer.analyze(
        review_text, rating_overall
    )

    # Create review
    review_id = ReviewModel.create_review(
        user_id=session['user_id'],
        movie_id=movie_id,
        rating_story=rating_story,
        rating_acting=rating_acting,
        rating_direction=rating_direction,
        rating_music=rating_music,
        rating_overall=rating_overall,
        review_text=review_text,
        favorite_character=favorite_character,
        sentiment=sentiment,
        is_approved=is_approved,
        is_rejected=is_rejected,
        rejection_reason=rej_reason
    )

    if review_id:
        # Vote for character if provided
        if favorite_character:
            MovieModel.vote_character(
                movie_id, session['user_id'], favorite_character
            )

        if is_rejected:
            profanity_result = profanity_filter.check_text(review_text)
            flash(
                f'Your review was auto-rejected due to inappropriate content. '
                f'Flagged words: {", ".join(profanity_result["flagged_words"])}. '
                f'Please remove them and try again.',
                'error'
            )
        else:
            flash('Review submitted successfully!', 'success')
    else:
        flash('Failed to submit review. Please try again.', 'error')

    return redirect(url_for('movies.movie_detail', movie_id=movie_id))


@review_bp.route('/review/<int:review_id>/edit', methods=['POST'])
def edit_review(review_id):
    """Edit an existing review."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    review = ReviewModel.get_review_by_id(review_id)
    if not review or review['user_id'] != session['user_id']:
        return jsonify({'error': 'Unauthorized'}), 403

    rating_story = float(request.form.get('rating_story',
                                           review['rating_story']))
    rating_acting = float(request.form.get('rating_acting',
                                            review['rating_acting']))
    rating_direction = float(request.form.get('rating_direction',
                                               review['rating_direction']))
    rating_music = float(request.form.get('rating_music',
                                           review['rating_music']))
    rating_overall = float(request.form.get('rating_overall',
                                             review['rating_overall']))
    review_text = request.form.get('review_text', review['review_text']).strip()
    favorite_character = request.form.get('favorite_character',
                                           review['favorite_character']).strip()

    # Check profanity
    profanity_filter = ProfanityFilter.get_instance()
    is_acceptable, rejection_reason = profanity_filter.is_review_acceptable(
        review_text
    )

    is_approved = 1
    is_rejected = 0
    rej_reason = ''

    if not is_acceptable:
        is_approved = 0
        is_rejected = 1
        rej_reason = rejection_reason

    # Analyze sentiment
    sentiment, confidence = SentimentAnalyzer.analyze(
        review_text, rating_overall
    )

    ReviewModel.update_review(
        review_id,
        rating_story=rating_story,
        rating_acting=rating_acting,
        rating_direction=rating_direction,
        rating_music=rating_music,
        rating_overall=rating_overall,
        review_text=review_text,
        favorite_character=favorite_character,
        sentiment=sentiment,
        is_approved=is_approved,
        is_rejected=is_rejected,
        rejection_reason=rej_reason
    )

    if is_rejected:
        flash('Review updated but flagged for inappropriate content.', 'warning')
    else:
        flash('Review updated successfully!', 'success')

    return redirect(url_for('movies.movie_detail',
                             movie_id=review['movie_id']))


@review_bp.route('/review/<int:review_id>/like', methods=['POST'])
def like_review(review_id):
    """Like a review (AJAX)."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    result = ReviewModel.like_review(review_id, session['user_id'])
    review = ReviewModel.get_review_by_id(review_id)

    return jsonify({
        'status': result,
        'likes': review['likes_count'] if review else 0,
        'dislikes': review['dislikes_count'] if review else 0
    })


@review_bp.route('/review/<int:review_id>/dislike', methods=['POST'])
def dislike_review(review_id):
    """Dislike a review (AJAX)."""
    if not session.get('user_id'):
        return jsonify({'error': 'Login required'}), 401

    result = ReviewModel.dislike_review(review_id, session['user_id'])
    review = ReviewModel.get_review_by_id(review_id)

    return jsonify({
        'status': result,
        'likes': review['likes_count'] if review else 0,
        'dislikes': review['dislikes_count'] if review else 0
    })


@review_bp.route('/review/<int:review_id>/report', methods=['POST'])
def report_review(review_id):
    """Report a review."""
    if not session.get('user_id'):
        flash('Please login to report a review.', 'error')
        return redirect(url_for('auth.login'))

    review = ReviewModel.get_review_by_id(review_id)
    if not review:
        flash('Review not found.', 'error')
        return redirect(url_for('main.index'))

    reason = request.form.get('reason', '').strip()
    if not reason:
        flash('Please provide a reason for reporting.', 'error')
        return redirect(url_for('movies.movie_detail',
                                 movie_id=review['movie_id']))

    # Handle proof file upload
    proof_file = request.files.get('proof_file')
    if not proof_file:
        flash('Please upload proof (JPG or PDF file).', 'error')
        return redirect(url_for('movies.movie_detail',
                                 movie_id=review['movie_id']))

    proof_filename = Helpers.save_uploaded_file(proof_file, 'report')
    if not proof_filename:
        flash('Invalid file format. Please upload JPG or PDF.', 'error')
        return redirect(url_for('movies.movie_detail',
                                 movie_id=review['movie_id']))

    report_id = ReportModel.create_report(
        reporter_user_id=session['user_id'],
        reported_user_id=review['user_id'],
        review_id=review_id,
        reason=reason,
        proof_file=proof_filename
    )

    if report_id:
        flash('Report submitted successfully. Admin will review it.', 'success')
    else:
        flash('Failed to submit report. Please try again.', 'error')

    return redirect(url_for('movies.movie_detail',
                             movie_id=review['movie_id']))