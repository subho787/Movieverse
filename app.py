"""
MovieVerse - Main Application Entry Point
Your Ultimate Movie Review Destination

CSE Project - Semester Final
Built with Flask, SQLite, Jinja2, Chart.js
"""

import os
import sys
from flask import Flask, session, g, redirect, url_for, request
from config import Config
from database import init_db, get_db_connection

# ============================================
# App Factory
# ============================================

def create_app():
    """Create and configure the Flask application."""

    app = Flask(__name__)
    app.config.from_object(Config)

    # Ensure directories exist
    ensure_directories(app)

    # Initialize database
    with app.app_context():
        init_db()

    # ---- Context Processor: Inject global variables ----
    @app.context_processor
    def inject_globals():
        return {
            'config': Config,
            'current_year': 2025,
            'app_name': 'MovieVerse',
        }

    # ---- Before Request: Load user session data ----
    @app.before_request
    def before_request():
        g.user = None
        if session.get('user_id'):
            try:
                conn = get_db_connection()
                user = conn.execute(
                    'SELECT * FROM users WHERE id = ?',
                    (session['user_id'],)
                ).fetchone()
                conn.close()

                if user:
                    g.user = dict(user)
                    # Update session with latest badge
                    session['badge_type'] = user['badge_type'] or 'none'
                    session['avatar'] = user['avatar'] or 'default_avatar.png'
                    session['full_name'] = user['full_name']
                    session['username'] = user['username']

                    # Check if banned
                    if user['is_banned']:
                        session.clear()
                        g.user = None
                else:
                    session.clear()
            except Exception:
                pass

    # ---- After Request: Security Headers ----
    @app.after_request
    def after_request(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        return response

    # ---- Error Handlers ----
    @app.errorhandler(404)
    def page_not_found(e):
        return render_error(404, "Page Not Found",
                            "The page you're looking for doesn't exist."), 404

    @app.errorhandler(500)
    def internal_error(e):
        return render_error(500, "Server Error",
                            "Something went wrong. Please try again later."), 500

    @app.errorhandler(403)
    def forbidden(e):
        return render_error(403, "Access Denied",
                            "You don't have permission to access this page."), 403

    # ---- Register Blueprints ----
    register_blueprints(app)

    # ---- Register CLI Commands ----
    register_cli_commands(app)

    return app


def render_error(code, title, message):
    """Render error page."""
    from flask import render_template_string
    template = '''
    {% extends 'base.html' %}
    {% block title %}{{ code }} - {{ title }}{% endblock %}
    {% block content %}
    <div class="container" style="padding-top:80px;text-align:center;">
        <div style="font-size:6rem;margin-bottom:16px;opacity:0.3;">
            {% if code == 404 %}🔍{% elif code == 500 %}⚠️{% elif code == 403 %}🔒{% else %}❌{% endif %}
        </div>
        <h1 style="font-size:3rem;margin-bottom:8px;">{{ code }}</h1>
        <h3 style="margin-bottom:16px;">{{ title }}</h3>
        <p class="text-muted" style="margin-bottom:24px;">{{ message }}</p>
        <a href="{{ url_for('main.index') }}" class="btn btn-primary">🏠 Go Home</a>
    </div>
    {% endblock %}
    '''
    from flask import render_template_string
    return render_template_string(template, code=code, title=title, message=message)


def ensure_directories(app):
    """Ensure upload directories exist."""
    dirs = [
        os.path.join(app.static_folder, 'uploads', 'avatars'),
        os.path.join(app.static_folder, 'uploads', 'posters'),
        os.path.join(app.static_folder, 'uploads', 'reports'),
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def register_blueprints(app):
    """Register all route blueprints."""
    from routes.main_routes import main_bp
    from routes.auth_routes import auth_bp
    from routes.movie_routes import movie_bp
    from routes.review_routes import review_bp
    from routes.admin_routes import admin_bp
    from routes.user_routes import user_bp
    from routes.watchlist_routes import watchlist_bp
    from routes.compare_routes import compare_bp
    from routes.analytics_routes import analytics_bp
    from routes.api_routes import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(movie_bp)
    app.register_blueprint(review_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(watchlist_bp)
    app.register_blueprint(compare_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(api_bp)


def register_cli_commands(app):
    """Register CLI commands for seeding, badge calculation, etc."""

    @app.cli.command('init-db')
    def cli_init_db():
        """Initialize the database."""
        with app.app_context():
            init_db()
        print("✅ Database initialized!")

    @app.cli.command('seed')
    def cli_seed():
        """Seed the database with sample movies."""
        with app.app_context():
            from data.sample_movies import seed_sample_movies
            seed_sample_movies()
        print("✅ Sample movies seeded!")

    @app.cli.command('calculate-badges')
    def cli_calculate_badges():
        """Manually calculate weekly badges."""
        with app.app_context():
            from utils.badge_calculator import BadgeCalculator
            result = BadgeCalculator.calculate_weekly_badges()
            print(f"✅ Badges calculated: {result}")

    @app.cli.command('create-admin')
    def cli_create_admin():
        """Set admin password."""
        import hashlib
        password = input("Enter admin password: ")
        hashed = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db_connection()
        conn.execute('''
            INSERT OR REPLACE INTO admin_settings (key, value)
            VALUES ('admin_password', ?)
        ''', (hashed,))
        conn.commit()
        conn.close()
        print("✅ Admin password set!")


# ============================================
# Run Application
# ============================================

app = create_app()

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════╗
    ║       🎬 MovieVerse Server Starting      ║
    ║                                          ║
    ║   URL: http://127.0.0.1:5000             ║
    ║   Admin: Search "admin" → Enter Panel    ║
    ║   Debug Mode: ON                         ║
    ║                                          ║
    ║   First time? Run:                       ║
    ║   flask seed    (add sample movies)      ║
    ║   flask create-admin (set admin pass)    ║
    ╚══════════════════════════════════════════╝
    """)

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )