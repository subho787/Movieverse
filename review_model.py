import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection


class ReviewModel:

    @staticmethod
    def create_review(user_id, movie_id, rating_story, rating_acting,
                      rating_direction, rating_music, rating_overall,
                      review_text='', favorite_character='',
                      sentiment='neutral', is_approved=1,
                      is_rejected=0, rejection_reason=''):
        """Create a new review."""
        conn = get_db_connection()
        try:
            conn.execute('''
                INSERT INTO reviews (user_id, movie_id, rating_story,
                    rating_acting, rating_direction, rating_music,
                    rating_overall, review_text, favorite_character,
                    sentiment, is_approved, is_rejected, rejection_reason)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, movie_id, rating_story, rating_acting,
                  rating_direction, rating_music, rating_overall,
                  review_text, favorite_character, sentiment,
                  is_approved, is_rejected, rejection_reason))
            conn.commit()
            review_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]

            # Update movie ratings if approved
            if is_approved:
                ReviewModel._update_movie_stats(movie_id, conn)

            # Log activity
            conn.execute('''
                INSERT INTO user_activity (user_id, activity_type, movie_id, details)
                VALUES (?, 'review', ?, ?)
            ''', (user_id, movie_id,
                  f'Rated {rating_overall}/5'))
            conn.commit()

            # Update website stats
            today = datetime.now().strftime('%Y-%m-%d')
            existing = conn.execute(
                'SELECT id FROM website_stats WHERE stat_date = ?', (today,)
            ).fetchone()
            if existing:
                conn.execute('''
                    UPDATE website_stats
                    SET total_reviews = total_reviews + 1,
                        new_reviews_today = new_reviews_today + 1
                    WHERE stat_date = ?
                ''', (today,))
            else:
                total_users = conn.execute(
                    'SELECT COUNT(*) FROM users'
                ).fetchone()[0]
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
                    VALUES (?, ?, ?, ?, 0, 1)
                ''', (today, total_users, total_reviews, total_movies))
            conn.commit()

            return review_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    @staticmethod
    def _update_movie_stats(movie_id, conn):
        """Update movie rating statistics."""
        stats = conn.execute('''
            SELECT AVG(rating_overall) as avg_rating,
                   COUNT(*) as total_count
            FROM reviews
            WHERE movie_id = ? AND is_approved = 1
        ''', (movie_id,)).fetchone()

        if stats:
            conn.execute('''
                UPDATE movies
                SET total_user_rating = COALESCE(?, 0),
                    total_rating_count = COALESCE(?, 0),
                    total_review_count = COALESCE(?, 0),
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (round(stats['avg_rating'] or 0, 2),
                  stats['total_count'] or 0,
                  stats['total_count'] or 0,
                  movie_id))

    @staticmethod
    def get_review_by_id(review_id):
        """Get a single review by ID."""
        conn = get_db_connection()
        try:
            review = conn.execute('''
                SELECT r.*, u.username, u.full_name, u.avatar, u.badge_type,
                       u.is_banned, m.title as movie_title
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                WHERE r.id = ?
            ''', (review_id,)).fetchone()
            return dict(review) if review else None
        finally:
            conn.close()

    @staticmethod
    def get_movie_reviews(movie_id, sort_by='recent', page=1, per_page=10):
        """Get all approved reviews for a movie."""
        conn = get_db_connection()
        try:
            order = 'r.created_at DESC'
            if sort_by == 'helpful':
                order = 'r.likes_count DESC'
            elif sort_by == 'rating_high':
                order = 'r.rating_overall DESC'
            elif sort_by == 'rating_low':
                order = 'r.rating_overall ASC'

            offset = (page - 1) * per_page
            reviews = conn.execute(f'''
                SELECT r.*, u.username, u.full_name, u.avatar,
                       u.badge_type, u.is_banned
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                WHERE r.movie_id = ? AND r.is_approved = 1
                ORDER BY {order}
                LIMIT ? OFFSET ?
            ''', (movie_id, per_page, offset)).fetchall()

            total = conn.execute('''
                SELECT COUNT(*) FROM reviews
                WHERE movie_id = ? AND is_approved = 1
            ''', (movie_id,)).fetchone()[0]

            return [dict(r) for r in reviews], total
        finally:
            conn.close()

    @staticmethod
    def get_user_review_for_movie(user_id, movie_id):
        """Check if user already reviewed a movie."""
        conn = get_db_connection()
        try:
            review = conn.execute('''
                SELECT * FROM reviews
                WHERE user_id = ? AND movie_id = ?
            ''', (user_id, movie_id)).fetchone()
            return dict(review) if review else None
        finally:
            conn.close()

    @staticmethod
    def update_review(review_id, **kwargs):
        """Update an existing review."""
        conn = get_db_connection()
        try:
            allowed_fields = [
                'rating_story', 'rating_acting', 'rating_direction',
                'rating_music', 'rating_overall', 'review_text',
                'favorite_character', 'sentiment', 'is_approved',
                'is_rejected', 'rejection_reason'
            ]
            updates = []
            values = []
            for field, value in kwargs.items():
                if field in allowed_fields:
                    updates.append(f"{field} = ?")
                    values.append(value)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                values.append(review_id)
                query = f"UPDATE reviews SET {', '.join(updates)} WHERE id = ?"
                conn.execute(query, values)
                conn.commit()

                # Update movie stats
                review = conn.execute(
                    'SELECT movie_id FROM reviews WHERE id = ?', (review_id,)
                ).fetchone()
                if review:
                    ReviewModel._update_movie_stats(review['movie_id'], conn)
                    conn.commit()
                return True
            return False
        finally:
            conn.close()

    @staticmethod
    def delete_review(review_id):
        """Delete a review."""
        conn = get_db_connection()
        try:
            review = conn.execute(
                'SELECT movie_id FROM reviews WHERE id = ?', (review_id,)
            ).fetchone()
            conn.execute('DELETE FROM reviews WHERE id = ?', (review_id,))
            conn.commit()
            if review:
                ReviewModel._update_movie_stats(review['movie_id'], conn)
                conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def like_review(review_id, user_id):
        """Like a review."""
        conn = get_db_connection()
        try:
            # Check existing vote
            existing = conn.execute('''
                SELECT vote_type FROM review_votes
                WHERE review_id = ? AND user_id = ?
            ''', (review_id, user_id)).fetchone()

            if existing:
                if existing['vote_type'] == 'like':
                    # Remove like
                    conn.execute('''
                        DELETE FROM review_votes
                        WHERE review_id = ? AND user_id = ?
                    ''', (review_id, user_id))
                    conn.execute('''
                        UPDATE reviews SET likes_count = MAX(0, likes_count - 1)
                        WHERE id = ?
                    ''', (review_id,))
                    conn.commit()
                    return 'removed'
                else:
                    # Change from dislike to like
                    conn.execute('''
                        UPDATE review_votes SET vote_type = 'like'
                        WHERE review_id = ? AND user_id = ?
                    ''', (review_id, user_id))
                    conn.execute('''
                        UPDATE reviews
                        SET likes_count = likes_count + 1,
                            dislikes_count = MAX(0, dislikes_count - 1)
                        WHERE id = ?
                    ''', (review_id,))
                    conn.commit()
                    return 'changed_to_like'
            else:
                conn.execute('''
                    INSERT INTO review_votes (review_id, user_id, vote_type)
                    VALUES (?, ?, 'like')
                ''', (review_id, user_id))
                conn.execute('''
                    UPDATE reviews SET likes_count = likes_count + 1
                    WHERE id = ?
                ''', (review_id,))
                conn.commit()
                return 'liked'
        except sqlite3.IntegrityError:
            return 'error'
        finally:
            conn.close()

    @staticmethod
    def dislike_review(review_id, user_id):
        """Dislike a review."""
        conn = get_db_connection()
        try:
            existing = conn.execute('''
                SELECT vote_type FROM review_votes
                WHERE review_id = ? AND user_id = ?
            ''', (review_id, user_id)).fetchone()

            if existing:
                if existing['vote_type'] == 'dislike':
                    conn.execute('''
                        DELETE FROM review_votes
                        WHERE review_id = ? AND user_id = ?
                    ''', (review_id, user_id))
                    conn.execute('''
                        UPDATE reviews
                        SET dislikes_count = MAX(0, dislikes_count - 1)
                        WHERE id = ?
                    ''', (review_id,))
                    conn.commit()
                    return 'removed'
                else:
                    conn.execute('''
                        UPDATE review_votes SET vote_type = 'dislike'
                        WHERE review_id = ? AND user_id = ?
                    ''', (review_id, user_id))
                    conn.execute('''
                        UPDATE reviews
                        SET dislikes_count = dislikes_count + 1,
                            likes_count = MAX(0, likes_count - 1)
                        WHERE id = ?
                    ''', (review_id,))
                    conn.commit()
                    return 'changed_to_dislike'
            else:
                conn.execute('''
                    INSERT INTO review_votes (review_id, user_id, vote_type)
                    VALUES (?, ?, 'dislike')
                ''', (review_id, user_id))
                conn.execute('''
                    UPDATE reviews SET dislikes_count = dislikes_count + 1
                    WHERE id = ?
                ''', (review_id,))
                conn.commit()
                return 'disliked'
        except sqlite3.IntegrityError:
            return 'error'
        finally:
            conn.close()

    @staticmethod
    def get_user_vote(review_id, user_id):
        """Get user's vote on a review."""
        conn = get_db_connection()
        try:
            vote = conn.execute('''
                SELECT vote_type FROM review_votes
                WHERE review_id = ? AND user_id = ?
            ''', (review_id, user_id)).fetchone()
            return vote['vote_type'] if vote else None
        finally:
            conn.close()

    @staticmethod
    def get_all_reviews_admin(page=1, per_page=20):
        """Get all reviews for admin panel."""
        conn = get_db_connection()
        try:
            offset = (page - 1) * per_page
            reviews = conn.execute('''
                SELECT r.*, u.username, u.full_name, u.is_banned,
                       m.title as movie_title
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                ORDER BY r.created_at DESC
                LIMIT ? OFFSET ?
            ''', (per_page, offset)).fetchall()
            total = conn.execute('SELECT COUNT(*) FROM reviews').fetchone()[0]
            return [dict(r) for r in reviews], total
        finally:
            conn.close()

    @staticmethod
    def get_pending_reviews(page=1, per_page=20):
        """Get reviews pending moderation."""
        conn = get_db_connection()
        try:
            offset = (page - 1) * per_page
            reviews = conn.execute('''
                SELECT r.*, u.username, u.full_name,
                       m.title as movie_title
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                WHERE r.is_rejected = 1
                ORDER BY r.created_at DESC
                LIMIT ? OFFSET ?
            ''', (per_page, offset)).fetchall()
            total = conn.execute(
                'SELECT COUNT(*) FROM reviews WHERE is_rejected = 1'
            ).fetchone()[0]
            return [dict(r) for r in reviews], total
        finally:
            conn.close()

    @staticmethod
    def approve_review(review_id):
        """Approve a review."""
        conn = get_db_connection()
        try:
            conn.execute('''
                UPDATE reviews
                SET is_approved = 1, is_rejected = 0, rejection_reason = ''
                WHERE id = ?
            ''', (review_id,))
            conn.commit()

            review = conn.execute(
                'SELECT movie_id FROM reviews WHERE id = ?', (review_id,)
            ).fetchone()
            if review:
                ReviewModel._update_movie_stats(review['movie_id'], conn)
                conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def reject_review(review_id, reason=''):
        """Reject a review."""
        conn = get_db_connection()
        try:
            conn.execute('''
                UPDATE reviews
                SET is_approved = 0, is_rejected = 1, rejection_reason = ?
                WHERE id = ?
            ''', (reason, review_id))
            conn.commit()

            review = conn.execute(
                'SELECT movie_id FROM reviews WHERE id = ?', (review_id,)
            ).fetchone()
            if review:
                ReviewModel._update_movie_stats(review['movie_id'], conn)
                conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_user_reviews_by_username(username):
        """Get all reviews by a specific username (admin use)."""
        conn = get_db_connection()
        try:
            reviews = conn.execute('''
                SELECT r.*, m.title as movie_title, m.poster as movie_poster
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                WHERE u.username = ?
                ORDER BY r.created_at DESC
            ''', (username,)).fetchall()
            return [dict(r) for r in reviews]
        finally:
            conn.close()

    @staticmethod
    def get_most_reviewed_movies(limit=10):
        """Get movies with most reviews."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT m.*, COUNT(r.id) as review_count
                FROM movies m
                INNER JOIN reviews r ON m.id = r.movie_id AND r.is_approved = 1
                GROUP BY m.id
                ORDER BY review_count DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_monthly_review_stats():
        """Get monthly review statistics for charts."""
        conn = get_db_connection()
        try:
            stats = conn.execute('''
                SELECT strftime('%Y-%m', created_at) as month,
                       COUNT(*) as review_count
                FROM reviews
                GROUP BY month
                ORDER BY month DESC
                LIMIT 12
            ''').fetchall()
            return [dict(s) for s in stats]
        finally:
            conn.close()

    @staticmethod
    def get_review_count_for_export():
        """Get all reviews data for Excel export."""
        conn = get_db_connection()
        try:
            reviews = conn.execute('''
                SELECT r.id as review_id, u.username, m.title as movie_title,
                       r.rating_story, r.rating_acting, r.rating_direction,
                       r.rating_music, r.rating_overall, r.review_text,
                       r.favorite_character, r.sentiment,
                       r.likes_count, r.dislikes_count,
                       r.is_approved, r.created_at
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                ORDER BY r.created_at DESC
            ''').fetchall()
            return [dict(r) for r in reviews]
        finally:
            conn.close()

    @staticmethod
    def get_total_review_count():
        """Get total approved review count."""
        conn = get_db_connection()
        try:
            result = conn.execute(
                'SELECT COUNT(*) FROM reviews WHERE is_approved = 1'
            ).fetchone()
            return result[0]
        finally:
            conn.close()

    @staticmethod
    def get_weekly_top_reviewers(limit=3):
        """Get top reviewers for the current week (for badges)."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            week_start = (now - timedelta(days=now.weekday())).strftime(
                '%Y-%m-%d 00:00:00'
            )

            reviewers = conn.execute('''
                SELECT u.id, u.username, u.full_name, u.avatar,
                       COUNT(r.id) as week_review_count
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                    AND u.is_banned = 0
                GROUP BY u.id
                ORDER BY week_review_count DESC
                LIMIT ?
            ''', (week_start, limit)).fetchall()
            return [dict(r) for r in reviewers]
        finally:
            conn.close()