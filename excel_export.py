"""
Excel Export Utility.
Uses pandas and openpyxl to create Excel files for admin download.
"""

import pandas as pd
import io
import os
from datetime import datetime
from database import get_db_connection
from config import Config


class ExcelExporter:

    @staticmethod
    def export_all_reviews():
        """Export all reviews to an Excel file and return file path."""
        conn = get_db_connection()
        try:
            query = '''
                SELECT
                    r.id as "Review ID",
                    u.username as "Username",
                    u.full_name as "Full Name",
                    m.title as "Movie Title",
                    m.genre as "Genre",
                    m.language as "Language",
                    r.rating_story as "Story Rating",
                    r.rating_acting as "Acting Rating",
                    r.rating_direction as "Direction Rating",
                    r.rating_music as "Music Rating",
                    r.rating_overall as "Overall Rating",
                    r.review_text as "Review Text",
                    r.favorite_character as "Favorite Character",
                    r.sentiment as "Sentiment",
                    r.likes_count as "Likes",
                    r.dislikes_count as "Dislikes",
                    CASE WHEN r.is_approved = 1 THEN 'Approved'
                         ELSE 'Rejected' END as "Status",
                    r.created_at as "Review Date",
                    CASE WHEN u.is_banned = 1 THEN 'BANNED'
                         ELSE 'Active' END as "User Status"
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                ORDER BY r.created_at DESC
            '''

            df = pd.read_sql_query(query, conn)

            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'all_reviews_{timestamp}.xlsx'
            filepath = os.path.join(Config.UPLOAD_FOLDER_REPORTS, filename)

            # Create Excel with formatting
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='All Reviews', index=False)

                # Auto-adjust column widths
                worksheet = writer.sheets['All Reviews']
                for i, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).map(len).max(),
                        len(col)
                    )
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[
                        chr(65 + i) if i < 26
                        else chr(64 + i // 26) + chr(65 + i % 26)
                    ].width = adjusted_width

            return filepath, filename
        finally:
            conn.close()

    @staticmethod
    def export_user_reviews(username):
        """Export reviews by a specific user."""
        conn = get_db_connection()
        try:
            query = '''
                SELECT
                    r.id as "Review ID",
                    m.title as "Movie Title",
                    m.genre as "Genre",
                    r.rating_story as "Story Rating",
                    r.rating_acting as "Acting Rating",
                    r.rating_direction as "Direction Rating",
                    r.rating_music as "Music Rating",
                    r.rating_overall as "Overall Rating",
                    r.review_text as "Review Text",
                    r.favorite_character as "Favorite Character",
                    r.sentiment as "Sentiment",
                    r.likes_count as "Likes",
                    r.dislikes_count as "Dislikes",
                    r.created_at as "Review Date"
                FROM reviews r
                JOIN users u ON r.user_id = u.id
                JOIN movies m ON r.movie_id = m.id
                WHERE u.username = ?
                ORDER BY r.created_at DESC
            '''

            df = pd.read_sql_query(query, conn, params=[username])

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'reviews_{username}_{timestamp}.xlsx'
            filepath = os.path.join(Config.UPLOAD_FOLDER_REPORTS, filename)

            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(
                    writer, sheet_name=f'{username} Reviews', index=False
                )

                worksheet = writer.sheets[f'{username} Reviews']
                for i, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).map(len).max(),
                        len(col)
                    )
                    adjusted_width = min(max_length + 2, 50)
                    col_letter = chr(65 + i) if i < 26 \
                        else chr(64 + i // 26) + chr(65 + i % 26)
                    worksheet.column_dimensions[col_letter].width = \
                        adjusted_width

            return filepath, filename
        finally:
            conn.close()

    @staticmethod
    def export_analytics():
        """Export analytics data to Excel."""
        conn = get_db_connection()
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'analytics_{timestamp}.xlsx'
            filepath = os.path.join(Config.UPLOAD_FOLDER_REPORTS, filename)

            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:

                # Sheet 1: Movie Statistics
                movie_df = pd.read_sql_query('''
                    SELECT title as "Movie", genre as "Genre",
                           language as "Language", director as "Director",
                           total_user_rating as "Avg Rating",
                           total_review_count as "Reviews",
                           view_count as "Views",
                           release_year as "Year"
                    FROM movies ORDER BY total_user_rating DESC
                ''', conn)
                movie_df.to_excel(
                    writer, sheet_name='Movies', index=False
                )

                # Sheet 2: User Statistics
                user_df = pd.read_sql_query('''
                    SELECT u.username as "Username",
                           u.full_name as "Name",
                           u.badge_type as "Badge",
                           COUNT(r.id) as "Total Reviews",
                           AVG(r.rating_overall) as "Avg Rating Given",
                           u.created_at as "Joined"
                    FROM users u
                    LEFT JOIN reviews r ON u.id = r.user_id
                    WHERE u.is_banned = 0
                    GROUP BY u.id
                    ORDER BY COUNT(r.id) DESC
                ''', conn)
                user_df.to_excel(
                    writer, sheet_name='Users', index=False
                )

                # Sheet 3: Monthly Review Trends
                monthly_df = pd.read_sql_query('''
                    SELECT strftime('%Y-%m', created_at) as "Month",
                           COUNT(*) as "Reviews",
                           AVG(rating_overall) as "Avg Rating"
                    FROM reviews
                    WHERE is_approved = 1
                    GROUP BY strftime('%Y-%m', created_at)
                    ORDER BY "Month" DESC
                ''', conn)
                monthly_df.to_excel(
                    writer, sheet_name='Monthly Trends', index=False
                )

                # Sheet 4: Genre Popularity
                genre_df = pd.read_sql_query('''
                    SELECT genre as "Genre",
                           COUNT(*) as "Movies",
                           AVG(total_user_rating) as "Avg Rating",
                           SUM(total_review_count) as "Total Reviews"
                    FROM movies
                    GROUP BY genre
                    ORDER BY SUM(total_review_count) DESC
                ''', conn)
                genre_df.to_excel(
                    writer, sheet_name='Genre Stats', index=False
                )

                # Sheet 5: Website Growth
                growth_df = pd.read_sql_query('''
                    SELECT stat_date as "Date",
                           total_users as "Total Users",
                           total_movies as "Total Movies",
                           total_reviews as "Total Reviews",
                           new_users_today as "New Users",
                           new_reviews_today as "New Reviews"
                    FROM website_stats
                    ORDER BY stat_date DESC
                ''', conn)
                growth_df.to_excel(
                    writer, sheet_name='Growth', index=False
                )

                # Auto-fit all sheets
                for sheet_name in writer.sheets:
                    worksheet = writer.sheets[sheet_name]
                    for column_cells in worksheet.columns:
                        max_length = 0
                        column_letter = column_cells[0].column_letter
                        for cell in column_cells:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except TypeError:
                                pass
                        adjusted_width = min(max_length + 2, 40)
                        worksheet.column_dimensions[column_letter].width = \
                            adjusted_width

            return filepath, filename
        finally:
            conn.close()

    @staticmethod
    def export_to_bytes(export_function, *args):
        """Export to bytes for direct download (in-memory)."""
        filepath, filename = export_function(*args)
        try:
            with open(filepath, 'rb') as f:
                file_bytes = f.read()
            # Clean up file after reading
            os.remove(filepath)
            return file_bytes, filename
        except Exception:
            return None, None