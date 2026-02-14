import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta
from database import get_db_connection


class UserModel:

    @staticmethod
    def hash_password(password):
        """Hash password using SHA-256 with salt."""
        salt = secrets.token_hex(16)
        hashed = hashlib.sha256((salt + password).encode()).hexdigest()
        return f"{salt}:{hashed}"

    @staticmethod
    def verify_password(stored_hash, password):
        """Verify password against stored hash."""
        try:
            salt, hashed = stored_hash.split(':')
            check_hash = hashlib.sha256((salt + password).encode()).hexdigest()
            return check_hash == hashed
        except (ValueError, AttributeError):
            return False

    @staticmethod
    def create_user(username, email, phone, password, full_name, gender, age,
                    cookies_accepted=0):
        """Create a new user account."""
        conn = get_db_connection()
        try:
            password_hash = UserModel.hash_password(password)
            conn.execute('''
                INSERT INTO users (username, email, phone, password_hash,
                                   full_name, gender, age, cookies_accepted)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (username, email, phone, password_hash, full_name,
                  gender, age, cookies_accepted))
            conn.commit()
            user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]

            # Log website stats
            today = datetime.now().strftime('%Y-%m-%d')
            existing = conn.execute(
                'SELECT id FROM website_stats WHERE stat_date = ?', (today,)
            ).fetchone()
            if existing:
                conn.execute('''
                    UPDATE website_stats
                    SET total_users = total_users + 1,
                        new_users_today = new_users_today + 1
                    WHERE stat_date = ?
                ''', (today,))
            else:
                total = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
                total_reviews = conn.execute(
                    'SELECT COUNT(*) FROM reviews'
                ).fetchone()[0]
                total_movies = conn.execute(
                    'SELECT COUNT(*) FROM movies'
                ).fetchone()[0]
                conn.execute('''
                    INSERT INTO website_stats
                    (stat_date, total_users, total_reviews, total_movies,
                     new_users_today, new_reviews_today)
                    VALUES (?, ?, ?, ?, 1, 0)
                ''', (today, total, total_reviews, total_movies))
            conn.commit()
            return user_id
        except sqlite3.IntegrityError as e:
            error_msg = str(e)
            if 'username' in error_msg:
                return 'username_exists'
            elif 'email' in error_msg:
                return 'email_exists'
            elif 'phone' in error_msg:
                return 'phone_exists'
            return 'error'
        finally:
            conn.close()

    @staticmethod
    def authenticate(identifier, password):
        """Authenticate user by username, email, or phone."""
        conn = get_db_connection()
        try:
            user = conn.execute('''
                SELECT * FROM users
                WHERE (username = ? OR email = ? OR phone = ?)
                AND is_banned = 0
            ''', (identifier, identifier, identifier)).fetchone()

            if user and UserModel.verify_password(user['password_hash'],
                                                   password):
                return dict(user)
            return None
        finally:
            conn.close()

    @staticmethod
    def get_user_by_id(user_id):
        """Get user by ID."""
        conn = get_db_connection()
        try:
            user = conn.execute(
                'SELECT * FROM users WHERE id = ?', (user_id,)
            ).fetchone()
            return dict(user) if user else None
        finally:
            conn.close()

    @staticmethod
    def get_user_by_username(username):
        """Get user by username."""
        conn = get_db_connection()
        try:
            user = conn.execute(
                'SELECT * FROM users WHERE username = ?', (username,)
            ).fetchone()
            return dict(user) if user else None
        finally:
            conn.close()

    @staticmethod
    def get_user_by_email(email):
        """Get user by email."""
        conn = get_db_connection()
        try:
            user = conn.execute(
                'SELECT * FROM users WHERE email = ?', (email,)
            ).fetchone()
            return dict(user) if user else None
        finally:
            conn.close()

    @staticmethod
    def check_username_exists(username):
        """Check if username already exists."""
        conn = get_db_connection()
        try:
            result = conn.execute(
                'SELECT id FROM users WHERE username = ?', (username,)
            ).fetchone()
            return result is not None
        finally:
            conn.close()

    @staticmethod
    def check_email_exists(email):
        """Check if email already exists."""
        conn = get_db_connection()
        try:
            result = conn.execute(
                'SELECT id FROM users WHERE email = ?', (email,)
            ).fetchone()
            return result is not None
        finally:
            conn.close()

    @staticmethod
    def check_phone_exists(phone):
        """Check if phone already exists."""
        conn = get_db_connection()
        try:
            result = conn.execute(
                'SELECT id FROM users WHERE phone = ?', (phone,)
            ).fetchone()
            return result is not None
        finally:
            conn.close()

    @staticmethod
    def update_profile(user_id, **kwargs):
        """Update user profile fields."""
        conn = get_db_connection()
        try:
            allowed_fields = [
                'full_name', 'gender', 'age', 'bio', 'avatar',
                'website_language', 'preferred_movie_languages',
                'preferred_genres', 'favorite_actors', 'onboarding_complete'
            ]
            updates = []
            values = []
            for field, value in kwargs.items():
                if field in allowed_fields:
                    updates.append(f"{field} = ?")
                    values.append(value)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                values.append(user_id)
                query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
                conn.execute(query, values)
                conn.commit()
                return True
            return False
        finally:
            conn.close()

    @staticmethod
    def update_password(user_id, new_password):
        """Update user password."""
        conn = get_db_connection()
        try:
            password_hash = UserModel.hash_password(new_password)
            conn.execute(
                'UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                (password_hash, user_id)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def update_avatar(user_id, avatar_filename):
        """Update user avatar."""
        conn = get_db_connection()
        try:
            conn.execute(
                'UPDATE users SET avatar = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                (avatar_filename, user_id)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def ban_user(user_id):
        """Ban a user and mark their reviews."""
        conn = get_db_connection()
        try:
            conn.execute(
                'UPDATE users SET is_banned = 1 WHERE id = ?', (user_id,)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def delete_user(user_id):
        """Fully delete user from database (used when banning)."""
        conn = get_db_connection()
        try:
            # Get user info before deletion for reference
            user = conn.execute(
                'SELECT username FROM users WHERE id = ?', (user_id,)
            ).fetchone()
            if user:
                # Mark all reviews from this user
                conn.execute('''
                    UPDATE reviews SET is_approved = 0
                    WHERE user_id = ?
                ''', (user_id,))
                # Ban the user (keep record for review display)
                conn.execute(
                    'UPDATE users SET is_banned = 1 WHERE id = ?', (user_id,)
                )
                conn.commit()
                return True
            return False
        finally:
            conn.close()

    @staticmethod
    def update_badge(user_id, badge_type):
        """Update user badge type."""
        conn = get_db_connection()
        try:
            conn.execute(
                'UPDATE users SET badge_type = ? WHERE id = ?',
                (badge_type, user_id)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_all_users(page=1, per_page=20):
        """Get all users with pagination."""
        conn = get_db_connection()
        try:
            offset = (page - 1) * per_page
            users = conn.execute('''
                SELECT id, username, email, phone, full_name, gender, age,
                       avatar, badge_type, is_banned, created_at
                FROM users ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            ''', (per_page, offset)).fetchall()
            total = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
            return [dict(u) for u in users], total
        finally:
            conn.close()

    @staticmethod
    def get_most_active_users(limit=10):
        """Get most active users by review count."""
        conn = get_db_connection()
        try:
            users = conn.execute('''
                SELECT u.id, u.username, u.full_name, u.avatar, u.badge_type,
                       COUNT(r.id) as review_count
                FROM users u
                LEFT JOIN reviews r ON u.id = r.user_id AND r.is_approved = 1
                WHERE u.is_banned = 0
                GROUP BY u.id
                ORDER BY review_count DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(u) for u in users]
        finally:
            conn.close()

    @staticmethod
    def get_top_reviewers(limit=7):
        """Get top 7 reviewers."""
        conn = get_db_connection()
        try:
            users = conn.execute('''
                SELECT u.id, u.username, u.full_name, u.avatar, u.badge_type,
                       COUNT(r.id) as review_count
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id AND r.is_approved = 1
                WHERE u.is_banned = 0
                GROUP BY u.id
                ORDER BY review_count DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(u) for u in users]
        finally:
            conn.close()

    @staticmethod
    def get_user_reviews(user_id):
        """Get all reviews by a user."""
        conn = get_db_connection()
        try:
            reviews = conn.execute('''
                SELECT r.*, m.title as movie_title, m.poster as movie_poster
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.user_id = ?
                ORDER BY r.created_at DESC
            ''', (user_id,)).fetchall()
            return [dict(r) for r in reviews]
        finally:
            conn.close()

    @staticmethod
    def get_user_activity(user_id, period='weekly'):
        """Get user activity for weekly/monthly breakdown."""
        conn = get_db_connection()
        try:
            if period == 'weekly':
                date_filter = datetime.now() - timedelta(days=7)
            else:
                date_filter = datetime.now() - timedelta(days=30)

            date_str = date_filter.strftime('%Y-%m-%d')

            activities = conn.execute('''
                SELECT * FROM user_activity
                WHERE user_id = ? AND created_at >= ?
                ORDER BY created_at DESC
            ''', (user_id, date_str)).fetchall()

            # Review stats
            review_stats = conn.execute('''
                SELECT
                    COUNT(*) as total_reviews,
                    AVG(rating_overall) as avg_rating
                FROM reviews
                WHERE user_id = ? AND created_at >= ?
            ''', (user_id, date_str)).fetchone()

            # Genre breakdown
            genre_stats = conn.execute('''
                SELECT m.genre, COUNT(*) as count
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.user_id = ? AND r.created_at >= ?
                GROUP BY m.genre
                ORDER BY count DESC
            ''', (user_id, date_str)).fetchall()

            return {
                'activities': [dict(a) for a in activities],
                'review_stats': dict(review_stats) if review_stats else {},
                'genre_stats': [dict(g) for g in genre_stats]
            }
        finally:
            conn.close()

    @staticmethod
    def get_user_genre_preference(user_id):
        """Get what genre user reviews most."""
        conn = get_db_connection()
        try:
            result = conn.execute('''
                SELECT m.genre, COUNT(*) as count,
                       AVG(r.rating_overall) as avg_rating
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.user_id = ?
                GROUP BY m.genre
                ORDER BY count DESC
            ''', (user_id,)).fetchall()
            return [dict(r) for r in result]
        finally:
            conn.close()

    @staticmethod
    def get_user_favorite_actor(user_id):
        """Get user's most reviewed actor based on their reviews."""
        conn = get_db_connection()
        try:
            reviews = conn.execute('''
                SELECT m.actor_names, m.actress_names,
                       r.rating_overall
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.user_id = ? AND r.rating_overall >= 4
                ORDER BY r.rating_overall DESC
            ''', (user_id,)).fetchall()

            actor_counts = {}
            for rev in reviews:
                actors = rev['actor_names'].split(',') if rev['actor_names'] else []
                actresses = rev['actress_names'].split(',') if rev['actress_names'] else []
                all_cast = actors + actresses
                for actor in all_cast:
                    actor = actor.strip()
                    if actor:
                        actor_counts[actor] = actor_counts.get(actor, 0) + 1

            if actor_counts:
                return max(actor_counts, key=actor_counts.get)
            return None
        finally:
            conn.close()

    @staticmethod
    def create_password_reset_token(user_id):
        """Create a password reset token."""
        conn = get_db_connection()
        try:
            token = secrets.token_urlsafe(32)
            expires_at = (datetime.now() + timedelta(hours=1)).strftime(
                '%Y-%m-%d %H:%M:%S'
            )
            conn.execute('''
                INSERT INTO password_reset_tokens (user_id, token, expires_at)
                VALUES (?, ?, ?)
            ''', (user_id, token, expires_at))
            conn.commit()
            return token
        finally:
            conn.close()

    @staticmethod
    def validate_reset_token(token):
        """Validate a password reset token."""
        conn = get_db_connection()
        try:
            result = conn.execute('''
                SELECT * FROM password_reset_tokens
                WHERE token = ? AND is_used = 0
                AND expires_at > CURRENT_TIMESTAMP
            ''', (token,)).fetchone()
            return dict(result) if result else None
        finally:
            conn.close()

    @staticmethod
    def use_reset_token(token):
        """Mark a reset token as used."""
        conn = get_db_connection()
        try:
            conn.execute(
                'UPDATE password_reset_tokens SET is_used = 1 WHERE token = ?',
                (token,)
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def get_leaderboard(limit=100):
        """Get leaderboard - top reviewers."""
        conn = get_db_connection()
        try:
            users = conn.execute('''
                SELECT u.id, u.username, u.full_name, u.avatar,
                       u.badge_type, COUNT(r.id) as review_count
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id AND r.is_approved = 1
                WHERE u.is_banned = 0
                GROUP BY u.id
                ORDER BY review_count DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(u) for u in users]
        finally:
            conn.close()

    @staticmethod
    def search_users(query):
        """Search users by username or full name."""
        conn = get_db_connection()
        try:
            users = conn.execute('''
                SELECT id, username, full_name, avatar, badge_type, is_banned
                FROM users
                WHERE username LIKE ? OR full_name LIKE ?
                ORDER BY username
            ''', (f'%{query}%', f'%{query}%')).fetchall()
            return [dict(u) for u in users]
        finally:
            conn.close()

    @staticmethod
    def get_user_review_count_this_week(user_id):
        """Get number of reviews by user this week."""
        conn = get_db_connection()
        try:
            # Get start of current week (Monday)
            now = datetime.now()
            start_of_week = now - timedelta(days=now.weekday())
            start_str = start_of_week.strftime('%Y-%m-%d 00:00:00')

            result = conn.execute('''
                SELECT COUNT(*) as count FROM reviews
                WHERE user_id = ? AND created_at >= ? AND is_approved = 1
            ''', (user_id, start_str)).fetchone()
            return result['count'] if result else 0
        finally:
            conn.close()

    @staticmethod
    def get_total_user_count():
        """Get total number of registered users."""
        conn = get_db_connection()
        try:
            result = conn.execute(
                'SELECT COUNT(*) FROM users WHERE is_banned = 0'
            ).fetchone()
            return result[0]
        finally:
            conn.close()