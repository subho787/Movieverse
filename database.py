import sqlite3
import os
from config import Config


def get_db_connection():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Initialize the entire database with all tables."""
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    os.makedirs(Config.UPLOAD_FOLDER_POSTERS, exist_ok=True)
    os.makedirs(Config.UPLOAD_FOLDER_AVATARS, exist_ok=True)
    os.makedirs(Config.UPLOAD_FOLDER_REPORTS, exist_ok=True)

    conn = get_db_connection()
    cursor = conn.cursor()

    # ========== USERS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            gender TEXT NOT NULL,
            age INTEGER NOT NULL,
            bio TEXT DEFAULT '',
            avatar TEXT DEFAULT 'default_avatar.png',
            website_language TEXT DEFAULT 'English',
            preferred_movie_languages TEXT DEFAULT 'English',
            preferred_genres TEXT DEFAULT '',
            favorite_actors TEXT DEFAULT '',
            cookies_accepted INTEGER DEFAULT 0,
            onboarding_complete INTEGER DEFAULT 0,
            is_banned INTEGER DEFAULT 0,
            badge_type TEXT DEFAULT 'none',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ========== ADMIN TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ========== MOVIES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            release_date TEXT NOT NULL,
            release_year INTEGER NOT NULL,
            genre TEXT NOT NULL,
            movie_type TEXT NOT NULL,
            language TEXT NOT NULL,
            director TEXT NOT NULL,
            cast_members TEXT NOT NULL,
            actor_names TEXT NOT NULL,
            actress_names TEXT DEFAULT '',
            character_names TEXT DEFAULT '',
            poster TEXT DEFAULT 'placeholder_poster.jpg',
            trailer_link TEXT DEFAULT '',
            available_platforms TEXT DEFAULT '',
            duration_minutes INTEGER DEFAULT 0,
            country TEXT DEFAULT '',
            critics_rating REAL DEFAULT 0.0,
            total_user_rating REAL DEFAULT 0.0,
            total_rating_count INTEGER DEFAULT 0,
            total_review_count INTEGER DEFAULT 0,
            view_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ========== REVIEWS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            rating_story REAL DEFAULT 0,
            rating_acting REAL DEFAULT 0,
            rating_direction REAL DEFAULT 0,
            rating_music REAL DEFAULT 0,
            rating_overall REAL DEFAULT 0,
            review_text TEXT DEFAULT '',
            favorite_character TEXT DEFAULT '',
            sentiment TEXT DEFAULT 'neutral',
            is_approved INTEGER DEFAULT 1,
            is_rejected INTEGER DEFAULT 0,
            rejection_reason TEXT DEFAULT '',
            likes_count INTEGER DEFAULT 0,
            dislikes_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE
        )
    ''')

    # ========== REVIEW LIKES/DISLIKES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS review_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            review_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            vote_type TEXT NOT NULL CHECK(vote_type IN ('like', 'dislike')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(review_id, user_id),
            FOREIGN KEY (review_id) REFERENCES reviews(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # ========== CHARACTER VOTES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS character_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            character_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(movie_id, user_id),
            FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # ========== WATCHLIST TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            list_type TEXT NOT NULL CHECK(list_type IN ('watch_later', 'favorite')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, movie_id, list_type),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE
        )
    ''')

    # ========== POLLS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS polls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            poll_type TEXT DEFAULT 'best_movie_month',
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        )
    ''')

    # ========== POLL OPTIONS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS poll_options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            movie_id INTEGER,
            option_text TEXT NOT NULL,
            vote_count INTEGER DEFAULT 0,
            FOREIGN KEY (poll_id) REFERENCES polls(id) ON DELETE CASCADE,
            FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE SET NULL
        )
    ''')

    # ========== POLL VOTES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS poll_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            option_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(poll_id, user_id),
            FOREIGN KEY (poll_id) REFERENCES polls(id) ON DELETE CASCADE,
            FOREIGN KEY (option_id) REFERENCES poll_options(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # ========== REPORTS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporter_user_id INTEGER NOT NULL,
            reported_user_id INTEGER NOT NULL,
            review_id INTEGER,
            reason TEXT NOT NULL,
            proof_file TEXT NOT NULL,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'reviewed', 'action_taken', 'dismissed')),
            admin_note TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (reporter_user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (reported_user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (review_id) REFERENCES reviews(id) ON DELETE SET NULL
        )
    ''')

    # ========== BADGE HISTORY TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS badge_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            badge_type TEXT NOT NULL CHECK(badge_type IN ('golden', 'silver', 'bronze')),
            week_start TEXT NOT NULL,
            week_end TEXT NOT NULL,
            review_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # ========== USER ACTIVITY LOG TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity_type TEXT NOT NULL,
            movie_id INTEGER,
            details TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE SET NULL
        )
    ''')

    # ========== NOTIFICATIONS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            admin_id INTEGER,
            notification_type TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # ========== WEBSITE STATS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS website_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stat_date TEXT UNIQUE NOT NULL,
            total_users INTEGER DEFAULT 0,
            total_reviews INTEGER DEFAULT 0,
            total_movies INTEGER DEFAULT 0,
            new_users_today INTEGER DEFAULT 0,
            new_reviews_today INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ========== PASSWORD RESET TOKENS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT UNIQUE NOT NULL,
            is_used INTEGER DEFAULT 0,
            expires_at TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # ========== CREATE INDEXES FOR PERFORMANCE ==========
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_phone ON users(phone)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_movies_title ON movies(title)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_movies_genre ON movies(genre)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_movies_language ON movies(language)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(release_year)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_movies_director ON movies(director)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_reviews_movie ON reviews(movie_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_reviews_approved ON reviews(is_approved)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_watchlist_user ON watchlist(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_activity_user ON user_activity(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_badge_history_user ON badge_history(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_character_votes_movie ON character_votes(movie_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_website_stats_date ON website_stats(stat_date)')

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully!")
    print(f"📁 Database location: {Config.DATABASE_PATH}")


if __name__ == '__main__':
    init_db()