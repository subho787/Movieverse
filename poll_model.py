import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection


class PollModel:

    @staticmethod
    def create_poll(question, poll_type='best_movie_month', options=None,
                    expires_days=30):
        """Create a new poll with options."""
        conn = get_db_connection()
        try:
            expires_at = (
                datetime.now() + timedelta(days=expires_days)
            ).strftime('%Y-%m-%d %H:%M:%S')

            conn.execute('''
                INSERT INTO polls (question, poll_type, expires_at)
                VALUES (?, ?, ?)
            ''', (question, poll_type, expires_at))
            conn.commit()
            poll_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]

            # Add options
            if options:
                for option in options:
                    movie_id = option.get('movie_id')
                    option_text = option.get('text', '')
                    conn.execute('''
                        INSERT INTO poll_options
                        (poll_id, movie_id, option_text)
                        VALUES (?, ?, ?)
                    ''', (poll_id, movie_id, option_text))

            conn.commit()
            return poll_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    @staticmethod
    def get_active_poll():
        """Get the currently active poll."""
        conn = get_db_connection()
        try:
            poll = conn.execute('''
                SELECT * FROM polls
                WHERE is_active = 1
                    AND expires_at > CURRENT_TIMESTAMP
                ORDER BY created_at DESC
                LIMIT 1
            ''').fetchone()

            if poll:
                poll_dict = dict(poll)
                # Get options with vote counts
                options = conn.execute('''
                    SELECT po.*, m.title as movie_title,
                           m.poster as movie_poster
                    FROM poll_options po
                    LEFT JOIN movies m ON po.movie_id = m.id
                    WHERE po.poll_id = ?
                    ORDER BY po.vote_count DESC
                ''', (poll_dict['id'],)).fetchall()
                poll_dict['options'] = [dict(o) for o in options]

                # Calculate total votes
                total_votes = sum(
                    o['vote_count'] for o in poll_dict['options']
                )
                poll_dict['total_votes'] = total_votes

                return poll_dict
            return None
        finally:
            conn.close()

    @staticmethod
    def vote_poll(poll_id, option_id, user_id):
        """Vote on a poll option."""
        conn = get_db_connection()
        try:
            # Check if user already voted
            existing = conn.execute('''
                SELECT id FROM poll_votes
                WHERE poll_id = ? AND user_id = ?
            ''', (poll_id, user_id)).fetchone()

            if existing:
                return 'already_voted'

            conn.execute('''
                INSERT INTO poll_votes (poll_id, option_id, user_id)
                VALUES (?, ?, ?)
            ''', (poll_id, option_id, user_id))

            conn.execute('''
                UPDATE poll_options
                SET vote_count = vote_count + 1
                WHERE id = ?
            ''', (option_id,))

            conn.commit()
            return 'voted'
        except sqlite3.IntegrityError:
            return 'already_voted'
        finally:
            conn.close()

    @staticmethod
    def has_user_voted(poll_id, user_id):
        """Check if user has already voted on a poll."""
        conn = get_db_connection()
        try:
            result = conn.execute('''
                SELECT option_id FROM poll_votes
                WHERE poll_id = ? AND user_id = ?
            ''', (poll_id, user_id)).fetchone()
            return result['option_id'] if result else None
        finally:
            conn.close()

    @staticmethod
    def get_poll_results(poll_id):
        """Get detailed poll results."""
        conn = get_db_connection()
        try:
            poll = conn.execute(
                'SELECT * FROM polls WHERE id = ?', (poll_id,)
            ).fetchone()

            if not poll:
                return None

            poll_dict = dict(poll)
            options = conn.execute('''
                SELECT po.*, m.title as movie_title,
                       m.poster as movie_poster
                FROM poll_options po
                LEFT JOIN movies m ON po.movie_id = m.id
                WHERE po.poll_id = ?
                ORDER BY po.vote_count DESC
            ''', (poll_id,)).fetchall()

            poll_dict['options'] = [dict(o) for o in options]
            total = sum(o['vote_count'] for o in poll_dict['options'])
            poll_dict['total_votes'] = total

            # Calculate percentages
            for opt in poll_dict['options']:
                if total > 0:
                    opt['percentage'] = round(
                        (opt['vote_count'] / total) * 100, 1
                    )
                else:
                    opt['percentage'] = 0

            return poll_dict
        finally:
            conn.close()

    @staticmethod
    def deactivate_poll(poll_id):
        """Deactivate a poll."""
        conn = get_db_connection()
        try:
            conn.execute(
                'UPDATE polls SET is_active = 0 WHERE id = ?', (poll_id,)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_all_polls():
        """Get all polls for admin."""
        conn = get_db_connection()
        try:
            polls = conn.execute('''
                SELECT p.*,
                    (SELECT SUM(vote_count) FROM poll_options
                     WHERE poll_id = p.id) as total_votes
                FROM polls p
                ORDER BY p.created_at DESC
            ''').fetchall()
            return [dict(p) for p in polls]
        finally:
            conn.close()

    @staticmethod
    def auto_create_monthly_poll():
        """Auto-create a 'Best Movie This Month' poll from top movies."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            month_name = now.strftime('%B %Y')

            # Check if poll already exists for this month
            existing = conn.execute('''
                SELECT id FROM polls
                WHERE question LIKE ?
                AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')
            ''', (f'%{month_name}%',)).fetchone()

            if existing:
                return existing['id']

            # Deactivate all previous polls
            conn.execute('UPDATE polls SET is_active = 0')

            # Get top 5 movies this month by rating
            month_start = now.replace(day=1).strftime('%Y-%m-%d')
            top_movies = conn.execute('''
                SELECT m.id, m.title
                FROM movies m
                INNER JOIN reviews r ON m.id = r.movie_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                GROUP BY m.id
                ORDER BY AVG(r.rating_overall) DESC
                LIMIT 5
            ''', (month_start,)).fetchall()

            if not top_movies:
                # If no reviews this month, get top rated overall
                top_movies = conn.execute('''
                    SELECT id, title FROM movies
                    ORDER BY total_user_rating DESC
                    LIMIT 5
                ''').fetchall()

            if top_movies:
                question = f"Best Movie of {month_name}?"
                expires_at = (
                    now.replace(day=1) + timedelta(days=32)
                ).replace(day=1).strftime('%Y-%m-%d 00:00:00')

                conn.execute('''
                    INSERT INTO polls (question, poll_type, expires_at)
                    VALUES (?, 'best_movie_month', ?)
                ''', (question, expires_at))
                conn.commit()
                poll_id = conn.execute(
                    'SELECT last_insert_rowid()'
                ).fetchone()[0]

                for movie in top_movies:
                    conn.execute('''
                        INSERT INTO poll_options
                        (poll_id, movie_id, option_text)
                        VALUES (?, ?, ?)
                    ''', (poll_id, movie['id'], movie['title']))

                conn.commit()
                return poll_id

            return None
        finally:
            conn.close()

    @staticmethod
    def delete_poll(poll_id):
        """Delete a poll and all its data."""
        conn = get_db_connection()
        try:
            conn.execute(
                'DELETE FROM poll_votes WHERE poll_id = ?', (poll_id,)
            )
            conn.execute(
                'DELETE FROM poll_options WHERE poll_id = ?', (poll_id,)
            )
            conn.execute('DELETE FROM polls WHERE id = ?', (poll_id,))
            conn.commit()
            return True
        finally:
            conn.close()