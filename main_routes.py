from flask import Blueprint, render_template

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    stats = {
        "total_movies": 0,
        "total_reviews": 0,
        "total_users": 0
    }

    return render_template(
        'index.html',
        trending_movies=[],
        most_reviewed=[],
        highest_rated=[],
        recommended=[],
        movie_of_week=None,
        best_actor=None,
        best_actress=None,
        poll=None,
        user_voted=None,
        all_movies=[],
        stats=stats
    )