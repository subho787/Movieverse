import sqlite3
from database import get_db_connection


class WatchlistModel:

    @staticmethod
    def add_to_watchlist(user_id, movie_id, list_type='watch_later'):
        """Add a movie to user's watchlist or favorites."""
        conn = get_db_connection()
        try:
            conn.execute('''
                INSERT INTO watchlist (user_id, movie_id, list_type)
                VALUES (?, ?, ?)
            ''', (user_id, movie_id, list_type))
            conn.commit()

            # Log activity
            activity_type = 'add_watchlist' if list_type == 'watch_later' else 'add_favorite'
            conn.execute('''
                INSERT INTO user_activity (user_id, activity_type, movie_id, details)
                VALUES (?, ?, ?, ?)
            ''', (user_id, activity_type, movie_id,
                  f'Added to {list_type}'))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # Already in list
        finally:
            conn.close()

    @staticmethod
    def remove_from_watchlist(user_id, movie_id, list_type='watch_later'):
        """Remove a movie from user's watchlist or favorites."""
        conn = get_db_connection()
        try:
            conn.execute('''
                DELETE FROM watchlist
                WHERE user_id = ? AND movie_id = ? AND list_type = ?
            ''', (user_id, movie_id, list_type))
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_user_watchlist(user_id, list_type='watch_later', page=1,
                           per_page=20):
        """Get user's watchlist or favorites with movie details."""
        conn = get_db_connection()
        try:
            offset = (page - 1) * per_page
            items = conn.execute('''
                SELECT w.id as watchlist_id, w.list_type, w.created_at as added_at,
                       m.*
                FROM watchlist w
                JOIN movies m ON w.movie_id = m.id
                WHERE w.user_id = ? AND w.list_type = ?
                ORDER BY w.created_at DESC
                LIMIT ? OFFSET ?
            ''', (user_id, list_type, per_page, offset)).fetchall()

            total = conn.execute('''
                SELECT COUNT(*) FROM watchlist
                WHERE user_id = ? AND list_type = ?
            ''', (user_id, list_type)).fetchone()[0]

            return [dict(i) for i in items], total
        finally:
            conn.close()

    @staticmethod
    def is_in_watchlist(user_id, movie_id, list_type='watch_later'):
        """Check if a movie is in user's watchlist."""
        conn = get_db_connection()
        try:
            result = conn.execute('''
                SELECT id FROM watchlist
                WHERE user_id = ? AND movie_id = ? AND list_type = ?
            ''', (user_id, movie_id, list_type)).fetchone()
            return result is not None
        finally:
            conn.close()

    @staticmethod
    def get_watchlist_count(user_id, list_type='watch_later'):
        """Get count of items in watchlist."""
        conn = get_db_connection()
        try:
            result = conn.execute('''
                SELECT COUNT(*) FROM watchlist
                WHERE user_id = ? AND list_type = ?
            ''', (user_id, list_type)).fetchone()
            return result[0]
        finally:
            conn.close()

    @staticmethod
    def get_all_user_lists(user_id):
        """Get both watchlist and favorites counts."""
        conn = get_db_connection()
        try:
            watch_later = conn.execute('''
                SELECT COUNT(*) FROM watchlist
                WHERE user_id = ? AND list_type = 'watch_later'
            ''', (user_id,)).fetchone()[0]

            favorites = conn.execute('''
                SELECT COUNT(*) FROM watchlist
                WHERE user_id = ? AND list_type = 'favorite'
            ''', (user_id,)).fetchone()[0]

            return {
                'watch_later_count': watch_later,
                'favorites_count': favorites
            }
        finally:
            conn.close()

    @staticmethod
    def toggle_watchlist(user_id, movie_id, list_type='watch_later'):
        """Toggle movie in watchlist (add if not present, remove if present)."""
        conn = get_db_connection()
        try:
            existing = conn.execute('''
                SELECT id FROM watchlist
                WHERE user_id = ? AND movie_id = ? AND list_type = ?
            ''', (user_id, movie_id, list_type)).fetchone()

            if existing:
                conn.execute('''
                    DELETE FROM watchlist
                    WHERE user_id = ? AND movie_id = ? AND list_type = ?
                ''', (user_id, movie_id, list_type))
                conn.commit()
                return 'removed'
            else:
                conn.execute('''
                    INSERT INTO watchlist (user_id, movie_id, list_type)
                    VALUES (?, ?, ?)
                ''', (user_id, movie_id, list_type))
                conn.commit()

                # Log activity
                activity_type = 'add_watchlist' if list_type == 'watch_later' else 'add_favorite'
                conn.execute('''
                    INSERT INTO user_activity
                    (user_id, activity_type, movie_id, details)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, activity_type, movie_id,
                      f'Added to {list_type}'))
                conn.commit()
                return 'added'
        except sqlite3.IntegrityError:
            return 'error'
        finally:
            conn.close()