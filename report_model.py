import sqlite3
from database import get_db_connection


class ReportModel:

    @staticmethod
    def create_report(reporter_user_id, reported_user_id, review_id,
                      reason, proof_file):
        """Create a new report against a user/review."""
        conn = get_db_connection()
        try:
            conn.execute('''
                INSERT INTO reports
                (reporter_user_id, reported_user_id, review_id,
                 reason, proof_file)
                VALUES (?, ?, ?, ?, ?)
            ''', (reporter_user_id, reported_user_id, review_id,
                  reason, proof_file))
            conn.commit()
            report_id = conn.execute(
                'SELECT last_insert_rowid()'
            ).fetchone()[0]

            # Create notification for admin
            conn.execute('''
                INSERT INTO notifications
                (admin_id, notification_type, message)
                VALUES (1, 'report', ?)
            ''', (f'New report #{report_id} from user #{reporter_user_id} '
                  f'against user #{reported_user_id}',))
            conn.commit()

            return report_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    @staticmethod
    def get_all_reports(status=None, page=1, per_page=20):
        """Get all reports with optional status filter."""
        conn = get_db_connection()
        try:
            offset = (page - 1) * per_page

            if status:
                reports = conn.execute('''
                    SELECT rp.*,
                           u1.username as reporter_username,
                           u1.full_name as reporter_name,
                           u2.username as reported_username,
                           u2.full_name as reported_name,
                           rv.review_text, rv.rating_overall,
                           m.title as movie_title
                    FROM reports rp
                    JOIN users u1 ON rp.reporter_user_id = u1.id
                    JOIN users u2 ON rp.reported_user_id = u2.id
                    LEFT JOIN reviews rv ON rp.review_id = rv.id
                    LEFT JOIN movies m ON rv.movie_id = m.id
                    WHERE rp.status = ?
                    ORDER BY rp.created_at DESC
                    LIMIT ? OFFSET ?
                ''', (status, per_page, offset)).fetchall()

                total = conn.execute(
                    'SELECT COUNT(*) FROM reports WHERE status = ?',
                    (status,)
                ).fetchone()[0]
            else:
                reports = conn.execute('''
                    SELECT rp.*,
                           u1.username as reporter_username,
                           u1.full_name as reporter_name,
                           u2.username as reported_username,
                           u2.full_name as reported_name,
                           rv.review_text, rv.rating_overall,
                           m.title as movie_title
                    FROM reports rp
                    JOIN users u1 ON rp.reporter_user_id = u1.id
                    JOIN users u2 ON rp.reported_user_id = u2.id
                    LEFT JOIN reviews rv ON rp.review_id = rv.id
                    LEFT JOIN movies m ON rv.movie_id = m.id
                    ORDER BY rp.created_at DESC
                    LIMIT ? OFFSET ?
                ''', (per_page, offset)).fetchall()

                total = conn.execute(
                    'SELECT COUNT(*) FROM reports'
                ).fetchone()[0]

            return [dict(r) for r in reports], total
        finally:
            conn.close()

    @staticmethod
    def get_report_by_id(report_id):
        """Get a single report with full details."""
        conn = get_db_connection()
        try:
            report = conn.execute('''
                SELECT rp.*,
                       u1.username as reporter_username,
                       u1.full_name as reporter_name,
                       u1.email as reporter_email,
                       u2.username as reported_username,
                       u2.full_name as reported_name,
                       u2.email as reported_email,
                       rv.review_text, rv.rating_overall,
                       rv.rating_story, rv.rating_acting,
                       rv.rating_direction, rv.rating_music,
                       m.title as movie_title
                FROM reports rp
                JOIN users u1 ON rp.reporter_user_id = u1.id
                JOIN users u2 ON rp.reported_user_id = u2.id
                LEFT JOIN reviews rv ON rp.review_id = rv.id
                LEFT JOIN movies m ON rv.movie_id = m.id
                WHERE rp.id = ?
            ''', (report_id,)).fetchone()
            return dict(report) if report else None
        finally:
            conn.close()

    @staticmethod
    def update_report_status(report_id, status, admin_note=''):
        """Update report status."""
        conn = get_db_connection()
        try:
            conn.execute('''
                UPDATE reports
                SET status = ?, admin_note = ?
                WHERE id = ?
            ''', (status, admin_note, report_id))
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_pending_reports_count():
        """Get count of pending reports."""
        conn = get_db_connection()
        try:
            result = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE status = 'pending'"
            ).fetchone()
            return result[0]
        finally:
            conn.close()

    @staticmethod
    def get_reports_for_user(reported_user_id):
        """Get all reports against a specific user."""
        conn = get_db_connection()
        try:
            reports = conn.execute('''
                SELECT rp.*,
                       u1.username as reporter_username,
                       rv.review_text,
                       m.title as movie_title
                FROM reports rp
                JOIN users u1 ON rp.reporter_user_id = u1.id
                LEFT JOIN reviews rv ON rp.review_id = rv.id
                LEFT JOIN movies m ON rv.movie_id = m.id
                WHERE rp.reported_user_id = ?
                ORDER BY rp.created_at DESC
            ''', (reported_user_id,)).fetchall()
            return [dict(r) for r in reports]
        finally:
            conn.close()

    @staticmethod
    def take_action_on_report(report_id, action, admin_note=''):
        """Take action on a report: delete review or ban user."""
        conn = get_db_connection()
        try:
            report = conn.execute(
                'SELECT * FROM reports WHERE id = ?', (report_id,)
            ).fetchone()

            if not report:
                return False

            if action == 'delete_review' and report['review_id']:
                # Delete the review
                review = conn.execute(
                    'SELECT movie_id FROM reviews WHERE id = ?',
                    (report['review_id'],)
                ).fetchone()
                conn.execute(
                    'DELETE FROM reviews WHERE id = ?',
                    (report['review_id'],)
                )
                if review:
                    # Recalculate movie stats
                    stats = conn.execute('''
                        SELECT AVG(rating_overall) as avg_rating,
                               COUNT(*) as total_count
                        FROM reviews
                        WHERE movie_id = ? AND is_approved = 1
                    ''', (review['movie_id'],)).fetchone()
                    conn.execute('''
                        UPDATE movies
                        SET total_user_rating = COALESCE(?, 0),
                            total_rating_count = COALESCE(?, 0),
                            total_review_count = COALESCE(?, 0)
                        WHERE id = ?
                    ''', (round(stats['avg_rating'] or 0, 2),
                          stats['total_count'] or 0,
                          stats['total_count'] or 0,
                          review['movie_id']))

            elif action == 'ban_user':
                # Ban the reported user
                conn.execute(
                    'UPDATE users SET is_banned = 1 WHERE id = ?',
                    (report['reported_user_id'],)
                )
                # Mark all their reviews
                conn.execute('''
                    UPDATE reviews SET is_approved = 0
                    WHERE user_id = ?
                ''', (report['reported_user_id'],))

            # Update report status
            conn.execute('''
                UPDATE reports
                SET status = 'action_taken', admin_note = ?
                WHERE id = ?
            ''', (admin_note or f'Action: {action}', report_id))

            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def dismiss_report(report_id, admin_note=''):
        """Dismiss a report without taking action."""
        conn = get_db_connection()
        try:
            conn.execute('''
                UPDATE reports
                SET status = 'dismissed', admin_note = ?
                WHERE id = ?
            ''', (admin_note or 'Report dismissed', report_id))
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_report_stats():
        """Get report statistics for admin dashboard."""
        conn = get_db_connection()
        try:
            stats = {}
            stats['total'] = conn.execute(
                'SELECT COUNT(*) FROM reports'
            ).fetchone()[0]
            stats['pending'] = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE status = 'pending'"
            ).fetchone()[0]
            stats['reviewed'] = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE status = 'reviewed'"
            ).fetchone()[0]
            stats['action_taken'] = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE status = 'action_taken'"
            ).fetchone()[0]
            stats['dismissed'] = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE status = 'dismissed'"
            ).fetchone()[0]
            return stats
        finally:
            conn.close()