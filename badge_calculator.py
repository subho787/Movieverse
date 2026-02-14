"""
Badge Calculator Utility.
Handles weekly badge calculation and scheduling logic.
Golden (#1), Silver (#2), Bronze (#3) for top weekly reviewers.
Recalculated every Sunday.
"""

from datetime import datetime, timedelta
from models.badge_model import BadgeModel
from database import get_db_connection


class BadgeCalculator:

    @staticmethod
    def check_and_update_badges():
        """
        Check if badges need updating.
        Should be called on every request or via a scheduled task.
        Badges are recalculated on Sunday.
        """
        now = datetime.now()

        # Check if it's Sunday
        if now.weekday() == 6:  # Sunday
            # Check if we already calculated today
            conn = get_db_connection()
            try:
                today_str = now.strftime('%Y-%m-%d')
                already_done = conn.execute('''
                    SELECT id FROM badge_history
                    WHERE DATE(created_at) = ?
                    LIMIT 1
                ''', (today_str,)).fetchone()

                if not already_done:
                    # Perform badge calculation
                    return BadgeCalculator.calculate_weekly_badges()
                return None
            finally:
                conn.close()
        return None

    @staticmethod
    def calculate_weekly_badges():
        """Calculate and assign weekly badges."""
        result = BadgeModel.calculate_and_assign_badges()
        return result

    @staticmethod
    def force_recalculate():
        """Force recalculate badges (admin action)."""
        return BadgeModel.calculate_and_assign_badges()

    @staticmethod
    def get_current_standings():
        """Get current weekly standings for leaderboard."""
        return BadgeModel.get_leaderboard_with_weekly_counts()

    @staticmethod
    def get_user_badge_info(user_id):
        """Get badge info for a specific user."""
        conn = get_db_connection()
        try:
            user = conn.execute(
                'SELECT badge_type FROM users WHERE id = ?', (user_id,)
            ).fetchone()

            if not user:
                return None

            now = datetime.now()
            start_of_week = (now - timedelta(days=now.weekday())).strftime(
                '%Y-%m-%d 00:00:00'
            )

            # Get user's weekly review count
            week_count = conn.execute('''
                SELECT COUNT(*) as count FROM reviews
                WHERE user_id = ? AND created_at >= ? AND is_approved = 1
            ''', (user_id, start_of_week)).fetchone()

            # Get user's rank this week
            rankings = conn.execute('''
                SELECT u.id, COUNT(r.id) as week_reviews
                FROM users u
                INNER JOIN reviews r ON u.id = r.user_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                    AND u.is_banned = 0
                GROUP BY u.id
                ORDER BY week_reviews DESC
            ''', (start_of_week,)).fetchall()

            user_rank = None
            for i, row in enumerate(rankings):
                if row['id'] == user_id:
                    user_rank = i + 1
                    break

            # Reviews needed for each badge position
            reviews_for_gold = BadgeModel.get_reviews_needed_for_position(1)
            reviews_for_silver = BadgeModel.get_reviews_needed_for_position(2)
            reviews_for_bronze = BadgeModel.get_reviews_needed_for_position(3)

            return {
                'current_badge': user['badge_type'],
                'weekly_reviews': week_count['count'] if week_count else 0,
                'current_rank': user_rank,
                'reviews_for_gold': reviews_for_gold,
                'reviews_for_silver': reviews_for_silver,
                'reviews_for_bronze': reviews_for_bronze,
                'badge_history': BadgeModel.get_badge_history(user_id)
            }
        finally:
            conn.close()

    @staticmethod
    def get_badge_css_class(badge_type):
        """Get CSS class for badge display."""
        badge_classes = {
            'golden': 'badge-golden',
            'silver': 'badge-silver',
            'bronze': 'badge-bronze',
            'none': 'badge-none'
        }
        return badge_classes.get(badge_type, 'badge-none')

    @staticmethod
    def get_badge_display_name(badge_type):
        """Get display name for badge."""
        names = {
            'golden': '🥇 Golden Badge',
            'silver': '🥈 Silver Badge',
            'bronze': '🥉 Bronze Badge',
            'none': 'No Badge'
        }
        return names.get(badge_type, 'No Badge')

    @staticmethod
    def get_time_until_next_calculation():
        """Get time remaining until next Sunday calculation."""
        now = datetime.now()
        days_until_sunday = (6 - now.weekday()) % 7
        if days_until_sunday == 0 and now.hour >= 23:
            days_until_sunday = 7

        next_sunday = now + timedelta(days=days_until_sunday)
        next_sunday = next_sunday.replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        time_diff = next_sunday - now
        hours = int(time_diff.total_seconds() // 3600)
        minutes = int((time_diff.total_seconds() % 3600) // 60)

        return {
            'days': days_until_sunday,
            'hours': hours,
            'minutes': minutes,
            'next_calculation': next_sunday.strftime('%Y-%m-%d %H:%M:%S')
        }