import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = 'movieverse_super_secret_key_2024_xK9mP2vL'
    DATABASE_PATH = os.path.join(BASE_DIR, 'data', 'movieverse.db')
    UPLOAD_FOLDER_POSTERS = os.path.join(BASE_DIR, 'static', 'uploads', 'posters')
    UPLOAD_FOLDER_AVATARS = os.path.join(BASE_DIR, 'static', 'uploads', 'avatars')
    UPLOAD_FOLDER_REPORTS = os.path.join(BASE_DIR, 'static', 'uploads', 'reports')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg'}
    ALLOWED_REPORT_EXTENSIONS = {'jpg', 'jpeg', 'pdf'}
    ADMIN_PASSWORD = 'admin123'
    ADMIN_SEARCH_TRIGGER = 'marked5'
    ITEMS_PER_PAGE = 20
    SLIDER_MOVIE_COUNT = 7
    LEADERBOARD_LIMIT = 100
    LOGIN_POPUP_INTERVAL = 60  # seconds
    BADGE_TOP_COUNT = 3  # golden, silver, bronze
    PROFANITY_ACTION = 'reject'  # auto reject on profanity

    # Password strength criteria
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_REQUIRE_UPPER = True
    PASSWORD_REQUIRE_LOWER = True
    PASSWORD_REQUIRE_DIGIT = True
    PASSWORD_REQUIRE_SPECIAL = True

    LANGUAGES = ['English', 'Bengali', 'Hindi']
    MOVIE_LANGUAGES = [
        'English', 'Bengali', 'Hindi', 'Tamil',
        'Telugu', 'Malayalam', 'Kannada', 'Marathi',
        'Punjabi', 'Gujarati'
    ]
    GENRES = [
        'Action', 'Comedy', 'Drama', 'Horror', 'Thriller',
        'Romance', 'Sci-Fi', 'Fantasy', 'Animation',
        'Documentary', 'Mystery', 'Adventure', 'Crime',
        'Musical', 'War', 'Western', 'Biography', 'Sport'
    ]