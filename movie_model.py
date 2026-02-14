import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection


class MovieModel:

    @staticmethod
    def create_movie(title, description, release_date, release_year, genre,
                     movie_type, language, director, cast_members,
                     actor_names, actress_names='', character_names='',
                     poster='placeholder_poster.jpg', trailer_link='',
                     available_platforms='', duration_minutes=0, country='',
                     critics_rating=0.0):
        """Add a new movie to the database."""
        conn = get_db_connection()
        try:
            conn.execute('''
                INSERT INTO movies (title, description, release_date,
                    release_year, genre, movie_type, language, director,
                    cast_members, actor_names, actress_names, character_names,
                    poster, trailer_link, available_platforms,
                    duration_minutes, country, critics_rating)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (title, description, release_date, release_year, genre,
                  movie_type, language, director, cast_members, actor_names,
                  actress_names, character_names, poster, trailer_link,
                  available_platforms, duration_minutes, country,
                  critics_rating))
            conn.commit()
            movie_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]

            # Update website stats
            today = datetime.now().strftime('%Y-%m-%d')
            existing = conn.execute(
                'SELECT id FROM website_stats WHERE stat_date = ?', (today,)
            ).fetchone()
            if existing:
                conn.execute('''
                    UPDATE website_stats SET total_movies = total_movies + 1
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
                    VALUES (?, ?, ?, ?, 0, 0)
                ''', (today, total_users, total_reviews, total_movies))
            conn.commit()
            return movie_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    @staticmethod
    def update_movie(movie_id, **kwargs):
        """Update movie details."""
        conn = get_db_connection()
        try:
            allowed_fields = [
                'title', 'description', 'release_date', 'release_year',
                'genre', 'movie_type', 'language', 'director',
                'cast_members', 'actor_names', 'actress_names',
                'character_names', 'poster', 'trailer_link',
                'available_platforms', 'duration_minutes', 'country',
                'critics_rating'
            ]
            updates = []
            values = []
            for field, value in kwargs.items():
                if field in allowed_fields:
                    updates.append(f"{field} = ?")
                    values.append(value)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                values.append(movie_id)
                query = f"UPDATE movies SET {', '.join(updates)} WHERE id = ?"
                conn.execute(query, values)
                conn.commit()
                return True
            return False
        finally:
            conn.close()

    @staticmethod
    def delete_movie(movie_id):
        """Delete a movie."""
        conn = get_db_connection()
        try:
            conn.execute('DELETE FROM movies WHERE id = ?', (movie_id,))
            conn.commit()
            return True
        finally:
            conn.close()

    @staticmethod
    def get_movie_by_id(movie_id):
        """Get a single movie by ID."""
        conn = get_db_connection()
        try:
            movie = conn.execute(
                'SELECT * FROM movies WHERE id = ?', (movie_id,)
            ).fetchone()
            if movie:
                # Increment view count
                conn.execute(
                    'UPDATE movies SET view_count = view_count + 1 WHERE id = ?',
                    (movie_id,)
                )
                conn.commit()
                return dict(movie)
            return None
        finally:
            conn.close()

    @staticmethod
    def get_movie_by_id_no_view(movie_id):
        """Get movie without incrementing view count."""
        conn = get_db_connection()
        try:
            movie = conn.execute(
                'SELECT * FROM movies WHERE id = ?', (movie_id,)
            ).fetchone()
            return dict(movie) if movie else None
        finally:
            conn.close()

    @staticmethod
    def get_all_movies(page=1, per_page=20):
        """Get all movies with pagination."""
        conn = get_db_connection()
        try:
            offset = (page - 1) * per_page
            movies = conn.execute('''
                SELECT * FROM movies
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            ''', (per_page, offset)).fetchall()
            total = conn.execute('SELECT COUNT(*) FROM movies').fetchone()[0]
            return [dict(m) for m in movies], total
        finally:
            conn.close()

    @staticmethod
    def search_movies(query):
        """Search movies by title."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT * FROM movies
                WHERE title LIKE ?
                ORDER BY total_user_rating DESC
            ''', (f'%{query}%',)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def search_by_actor(actor_name):
        """Search movies by actor/actress name."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT * FROM movies
                WHERE actor_names LIKE ? OR actress_names LIKE ?
                    OR cast_members LIKE ? OR character_names LIKE ?
                ORDER BY total_user_rating DESC
            ''', (f'%{actor_name}%', f'%{actor_name}%',
                  f'%{actor_name}%', f'%{actor_name}%')).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def search_by_director(director_name):
        """Search movies by director name."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT * FROM movies
                WHERE director LIKE ?
                ORDER BY total_user_rating DESC
            ''', (f'%{director_name}%',)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def filter_movies(genre=None, language=None, year=None,
                      min_rating=None, movie_type=None,
                      page=1, per_page=20):
        """Filter movies by various criteria."""
        conn = get_db_connection()
        try:
            query = 'SELECT * FROM movies WHERE 1=1'
            params = []

            if genre:
                query += ' AND genre LIKE ?'
                params.append(f'%{genre}%')
            if language:
                query += ' AND language LIKE ?'
                params.append(f'%{language}%')
            if year:
                query += ' AND release_year = ?'
                params.append(int(year))
            if min_rating:
                query += ' AND total_user_rating >= ?'
                params.append(float(min_rating))
            if movie_type:
                query += ' AND movie_type LIKE ?'
                params.append(f'%{movie_type}%')

            # Get total count
            count_query = query.replace('SELECT *', 'SELECT COUNT(*)')
            total = conn.execute(count_query, params).fetchone()[0]

            # Add pagination
            query += ' ORDER BY total_user_rating DESC LIMIT ? OFFSET ?'
            offset = (page - 1) * per_page
            params.extend([per_page, offset])

            movies = conn.execute(query, params).fetchall()
            return [dict(m) for m in movies], total
        finally:
            conn.close()

    @staticmethod
    def get_trending_movies(limit=7):
        """Get trending movies based on ratings and review count."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT * FROM movies
                ORDER BY (total_user_rating * 0.6 +
                         total_review_count * 0.3 +
                         view_count * 0.1) DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_most_reviewed(limit=10):
        """Get most reviewed movies."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT * FROM movies
                ORDER BY total_review_count DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_highest_rated_this_month(limit=10):
        """Get highest rated movies this month."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            month_start = now.replace(day=1).strftime('%Y-%m-%d')

            movies = conn.execute('''
                SELECT m.*, AVG(r.rating_overall) as month_avg
                FROM movies m
                INNER JOIN reviews r ON m.id = r.movie_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                GROUP BY m.id
                ORDER BY month_avg DESC
                LIMIT ?
            ''', (month_start, limit)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_most_viewed(limit=10):
        """Get most viewed movies."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT * FROM movies
                ORDER BY view_count DESC
                LIMIT ?
            ''', (limit,)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_movie_of_the_week():
        """Get movie of the week based on this week's reviews."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            week_start = (now - timedelta(days=now.weekday())).strftime(
                '%Y-%m-%d'
            )
            movie = conn.execute('''
                SELECT m.*, AVG(r.rating_overall) as week_avg,
                       COUNT(r.id) as week_reviews
                FROM movies m
                INNER JOIN reviews r ON m.id = r.movie_id
                WHERE r.created_at >= ? AND r.is_approved = 1
                GROUP BY m.id
                ORDER BY (week_avg * 0.7 + week_reviews * 0.3) DESC
                LIMIT 1
            ''', (week_start,)).fetchone()
            return dict(movie) if movie else None
        finally:
            conn.close()

    @staticmethod
    def get_best_actor_of_month():
        """Get best actor of the month based on reviews."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            month_start = now.replace(day=1).strftime('%Y-%m-%d')

            movies = conn.execute('''
                SELECT m.actor_names, AVG(r.rating_acting) as avg_acting
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.created_at >= ? AND r.is_approved = 1
                GROUP BY m.id
                ORDER BY avg_acting DESC
                LIMIT 10
            ''', (month_start,)).fetchall()

            actor_scores = {}
            for m in movies:
                actors = m['actor_names'].split(',') if m['actor_names'] else []
                for actor in actors:
                    actor = actor.strip()
                    if actor:
                        if actor not in actor_scores:
                            actor_scores[actor] = []
                        actor_scores[actor].append(m['avg_acting'])

            if actor_scores:
                best = max(actor_scores.items(),
                          key=lambda x: sum(x[1]) / len(x[1]))
                return {
                    'name': best[0],
                    'avg_rating': round(sum(best[1]) / len(best[1]), 2)
                }
            return None
        finally:
            conn.close()

    @staticmethod
    def get_best_actress_of_month():
        """Get best actress of the month based on reviews."""
        conn = get_db_connection()
        try:
            now = datetime.now()
            month_start = now.replace(day=1).strftime('%Y-%m-%d')

            movies = conn.execute('''
                SELECT m.actress_names, AVG(r.rating_acting) as avg_acting
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.created_at >= ? AND r.is_approved = 1
                GROUP BY m.id
                ORDER BY avg_acting DESC
                LIMIT 10
            ''', (month_start,)).fetchall()

            actress_scores = {}
            for m in movies:
                actresses = m['actress_names'].split(',') if m['actress_names'] else []
                for actress in actresses:
                    actress = actress.strip()
                    if actress:
                        if actress not in actress_scores:
                            actress_scores[actress] = []
                        actress_scores[actress].append(m['avg_acting'])

            if actress_scores:
                best = max(actress_scores.items(),
                          key=lambda x: sum(x[1]) / len(x[1]))
                return {
                    'name': best[0],
                    'avg_rating': round(sum(best[1]) / len(best[1]), 2)
                }
            return None
        finally:
            conn.close()

    @staticmethod
    def get_recommended_movies(user_id, limit=10):
        """Get recommended movies for a user based on preferences."""
        conn = get_db_connection()
        try:
            user = conn.execute(
                'SELECT preferred_genres, preferred_movie_languages FROM users WHERE id = ?',
                (user_id,)
            ).fetchone()

            if not user:
                return MovieModel.get_trending_movies(limit)

            preferred_genres = user['preferred_genres'] or ''
            preferred_langs = user['preferred_movie_languages'] or ''

            # Get movies user already reviewed
            reviewed_ids = conn.execute(
                'SELECT movie_id FROM reviews WHERE user_id = ?', (user_id,)
            ).fetchall()
            reviewed_set = {r['movie_id'] for r in reviewed_ids}

            query = 'SELECT * FROM movies WHERE 1=1'
            params = []

            genre_conditions = []
            for genre in preferred_genres.split(','):
                genre = genre.strip()
                if genre:
                    genre_conditions.append('genre LIKE ?')
                    params.append(f'%{genre}%')

            lang_conditions = []
            for lang in preferred_langs.split(','):
                lang = lang.strip()
                if lang:
                    lang_conditions.append('language LIKE ?')
                    params.append(f'%{lang}%')

            if genre_conditions:
                query += f' AND ({" OR ".join(genre_conditions)})'
            if lang_conditions:
                query += f' AND ({" OR ".join(lang_conditions)})'

            query += ' ORDER BY total_user_rating DESC LIMIT ?'
            params.append(limit + len(reviewed_set))

            movies = conn.execute(query, params).fetchall()
            result = [dict(m) for m in movies if m['id'] not in reviewed_set]

            if len(result) < limit:
                trending = MovieModel.get_trending_movies(limit)
                existing_ids = {m['id'] for m in result}
                for m in trending:
                    if m['id'] not in existing_ids and m['id'] not in reviewed_set:
                        result.append(m)
                    if len(result) >= limit:
                        break

            return result[:limit]
        finally:
            conn.close()

    @staticmethod
    def get_similar_movies(movie_id, limit=6):
        """Get similar movies based on genre and language."""
        conn = get_db_connection()
        try:
            movie = conn.execute(
                'SELECT genre, language FROM movies WHERE id = ?', (movie_id,)
            ).fetchone()

            if not movie:
                return []

            movies = conn.execute('''
                SELECT * FROM movies
                WHERE id != ? AND (genre LIKE ? OR language = ?)
                ORDER BY total_user_rating DESC
                LIMIT ?
            ''', (movie_id, f'%{movie["genre"].split(",")[0].strip()}%',
                  movie['language'], limit)).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_character_votes(movie_id):
        """Get character vote counts for a movie."""
        conn = get_db_connection()
        try:
            votes = conn.execute('''
                SELECT character_name, COUNT(*) as vote_count
                FROM character_votes
                WHERE movie_id = ?
                GROUP BY character_name
                ORDER BY vote_count DESC
            ''', (movie_id,)).fetchall()
            return [dict(v) for v in votes]
        finally:
            conn.close()

    @staticmethod
    def vote_character(movie_id, user_id, character_name):
        """Vote for a favorite character in a movie."""
        conn = get_db_connection()
        try:
            # Check if user already voted for this movie
            existing = conn.execute('''
                SELECT id FROM character_votes
                WHERE movie_id = ? AND user_id = ?
            ''', (movie_id, user_id)).fetchone()

            if existing:
                # Update existing vote
                conn.execute('''
                    UPDATE character_votes
                    SET character_name = ?
                    WHERE movie_id = ? AND user_id = ?
                ''', (character_name, movie_id, user_id))
            else:
                conn.execute('''
                    INSERT INTO character_votes (movie_id, user_id, character_name)
                    VALUES (?, ?, ?)
                ''', (movie_id, user_id, character_name))

            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    @staticmethod
    def update_movie_ratings(movie_id):
        """Recalculate movie rating stats."""
        conn = get_db_connection()
        try:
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
                        total_review_count = COALESCE(?, 0)
                    WHERE id = ?
                ''', (round(stats['avg_rating'] or 0, 2),
                      stats['total_count'] or 0,
                      stats['total_count'] or 0,
                      movie_id))
                conn.commit()
        finally:
            conn.close()

    @staticmethod
    def get_genre_popularity():
        """Get genre popularity stats."""
        conn = get_db_connection()
        try:
            results = conn.execute('''
                SELECT genre, COUNT(*) as movie_count,
                       AVG(total_user_rating) as avg_rating
                FROM movies
                GROUP BY genre
                ORDER BY movie_count DESC
            ''').fetchall()
            return [dict(r) for r in results]
        finally:
            conn.close()

    @staticmethod
    def get_most_popular_actor():
        """Get most popular actor across all movies."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT actor_names, total_user_rating, total_review_count
                FROM movies
                WHERE total_review_count > 0
            ''').fetchall()

            actor_stats = {}
            for m in movies:
                actors = m['actor_names'].split(',') if m['actor_names'] else []
                for actor in actors:
                    actor = actor.strip()
                    if actor:
                        if actor not in actor_stats:
                            actor_stats[actor] = {
                                'total_rating': 0, 'count': 0, 'movies': 0
                            }
                        actor_stats[actor]['total_rating'] += m['total_user_rating']
                        actor_stats[actor]['count'] += m['total_review_count']
                        actor_stats[actor]['movies'] += 1

            if actor_stats:
                sorted_actors = sorted(
                    actor_stats.items(),
                    key=lambda x: x[1]['count'], reverse=True
                )
                return [
                    {
                        'name': name,
                        'movie_count': stats['movies'],
                        'avg_rating': round(
                            stats['total_rating'] / stats['movies'], 2
                        ) if stats['movies'] > 0 else 0
                    }
                    for name, stats in sorted_actors[:10]
                ]
            return []
        finally:
            conn.close()

    @staticmethod
    def get_total_movie_count():
        """Get total number of movies."""
        conn = get_db_connection()
        try:
            result = conn.execute('SELECT COUNT(*) FROM movies').fetchone()
            return result[0]
        finally:
            conn.close()

    @staticmethod
    def get_all_movies_for_comparison():
        """Get minimal movie data for comparison selector."""
        conn = get_db_connection()
        try:
            movies = conn.execute('''
                SELECT id, title, poster, total_user_rating
                FROM movies ORDER BY title
            ''').fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()

    @staticmethod
    def get_movies_for_compare(movie_ids):
        """Get full movie details for comparison."""
        conn = get_db_connection()
        try:
            placeholders = ','.join(['?' for _ in movie_ids])
            movies = conn.execute(f'''
                SELECT * FROM movies WHERE id IN ({placeholders})
            ''', movie_ids).fetchall()
            return [dict(m) for m in movies]
        finally:
            conn.close()