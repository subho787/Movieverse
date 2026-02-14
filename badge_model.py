import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection


class BadgeModel:

    @staticmethod
    def get_weekly_top_reviewers(limit=3):
        """Get top 3 reviewers for the current week."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            # Start of current week (Monday)
            start_of_week = (now - timedelta(days=now.weekday())).strftime(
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
                HAVING week_review_count > 0
                ORDER BY week_review_count DESC
                LIMIT ?
            ''', (start_of_week, limit)).fetchall()
            return [dict(r) for r in reviewers]
        finally:
            conn.close()

    @staticmethod
    def calculate_and_assign_badges():
        """Calculate badges for the week and assign to users.
        Called every Sunday or on demand.
        Golden = #1, Silver = #2, Bronze = #3 reviewer of the week.
        """
        conn = get_db_connection()
        try:
            now = datetime.now()
            start_of_week = (now - timedelta(days=now.weekday())).strftime(
                '%Y-%m-%d 00:00:00'
            )
            end_of_week = (
                now - timedelta(days=now.weekday()) + timedelta(days=6)
            ).strftime('%Y-%m-%d 23:59:59')

            # Reset all badges first
            conn.execute("UPDATE users SET badge_type = 'none'")

            # Get top 3 reviewers this week
            top_reviewers = conn.execute('''
                SELECT u.id, u.username,
                       COUNT(r.id) as week_review_count
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                    AND u.is_banned = 0
                GROUP BY u.id
                HAVING week_review_count > 0
                ORDER BY week_review_count DESC
                LIMIT 3
            ''', (start_of_week,)).fetchall()

            badge_types = ['golden', 'silver', 'bronze']
            assigned = []

            for i, reviewer in enumerate(top_reviewers):
                if i < len(badge_types):
                    badge = badge_types[i]
                    user_id = reviewer['id']

                    # Update user badge
                    conn.execute(
                        'UPDATE users SET badge_type = ? WHERE id = ?',
                        (badge, user_id)
                    )

                    # Record in badge history
                    conn.execute('''
                        INSERT INTO badge_history
                        (user_id, badge_type, week_start, week_end,
                         review_count)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (user_id, badge, start_of_week, end_of_week,
                          reviewer['week_review_count']))

                    # Create notification
                    badge_names = {
                        'golden': 'Golden 🥇',
                        'silver': 'Silver 🥈',
                        'bronze': 'Bronze 🥉'
                    }
                    conn.execute('''
                        INSERT INTO notifications
                        (user_id, notification_type, message)
                        VALUES (?, 'badge', ?)
                    ''', (user_id,
                          f'Congratulations! You earned the {badge_names[badge]} '
                          f'Badge this week with {reviewer["week_review_count"]} '
                          f'reviews!'))

                    assigned.append({
                        'user_id': user_id,
                        'username': reviewer['username'],
                        'badge': badge,
                        'review_count': reviewer['week_review_count']
                    })

            conn.commit()
            return assigned
        finally:
            conn.close()

    @staticmethod
    def get_badge_history(user_id):
        """Get badge history for a user."""
        conn = get_db_connection()
        try:
            history = conn.execute('''
                SELECT * FROM badge_history
                WHERE user_id = ?
                ORDER BY created_at DESC
            ''', (user_id,)).fetchall()
            return [dict(h) for h in history]
        finally:
            conn.close()

    @staticmethod
    def get_current_badge_holders():
        """Get users who currently hold badges."""
        conn = get_db_connection()
        try:
            holders = conn.execute('''
                SELECT id, username, full_name, avatar, badge_type
                FROM users
                WHERE badge_type IN ('golden', 'silver', 'bronze')
                    AND is_banned = 0
                ORDER BY
                    CASE badge_type
                        WHEN 'golden' THEN 1
                        WHEN 'silver' THEN 2
                        WHEN 'bronze' THEN 3
                    END
            ''').fetchall()
            return [dict(h) for h in holders]
        finally:
            conn.close()

    @staticmethod
    def get_leaderboard_with_weekly_counts(limit=100):
        """Get leaderboard with weekly review counts for badge race."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            start_of_week = (now - timedelta(days=now.weekday())).strftime(
                '%Y-%m-%d 00:00:00'
            )

            leaderboard = conn.execute('''
                SELECT u.id, u.username, u.full_name, u.avatar,
                       u.badge_type,
                       COUNT(r.id) as total_reviews,
                       SUM(CASE WHEN r.created_at >= ? THEN 1 ELSE 0 END)
                           as week_reviews
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id AND r.is_approved = 1
                WHERE u.is_banned = 0
                GROUP BY u.id
                ORDER BY week_reviews DESC, total_reviews DESC
                LIMIT ?
            ''', (start_of_week, limit)).fetchall()
            return [dict(l) for l in leaderboard]
        finally:
            conn.close()

    @staticmethod
    def get_reviews_needed_for_position(target_position):
        """Calculate how many reviews needed to reach a position."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            start_of_week = (now - timedelta(days=now.weekday())).strftime(
                '%Y-%m-%d 00:00:00'
            )

            result = conn.execute('''
                SELECT COUNT(r.id) as week_reviews
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                    AND u.is_banned = 0
                GROUP BY u.id
                ORDER BY week_reviews DESC
                LIMIT 1 OFFSET ?
            ''', (start_of_week, target_position - 1)).fetchone()

            if result:
                return result['week_reviews']
            return 0
        finally:
            conn.close()

    @staticmethod
    def should_recalculate():
        """Check if it's Sunday and badges should be recalculated."""
        now = datetime.now()
        return now.weekday() == 6  # 6 = Sunday

    @staticmethod
    def get_all_badge_history(limit=50):
        """Get all badge history for admin."""
        conn = get_db_connection()
        try:
            history = conn.execute('''
                SELECT bh.*, u.username, u.full_name
                FROM badge_history bh
                JOIN users u ON bh.user_id = u.id
                ORDER BY bh.created_at DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(h) for h in history]
        finally:
            conn.close()