"""
Movie Recommendation Engine.
Uses collaborative filtering concepts with numpy and pandas.
Recommends based on: user ratings, genre preference, language preference.
"""

import numpy as np
import pandas as pd
from database import get_db_connection


class RecommendationEngine:

    @staticmethod
    def get_recommendations(user_id, limit=10):
        """
        Get personalized movie recommendations for a user.
        Combines content-based and collaborative approaches.
        """
        conn = get_db_connection()
        try:
            # Get user preferences
            user = conn.execute('''
                SELECT preferred_genres, preferred_movie_languages,
                       favorite_actors
                FROM users WHERE id = ?
            ''', (user_id,)).fetchone()

            if not user:
                return RecommendationEngine._get_popular_movies(conn, limit)

            # Get user's past reviews
            user_reviews = conn.execute('''
                SELECT r.movie_id, r.rating_overall, m.genre,
                       m.language, m.actor_names, m.director
                FROM reviews r
                JOIN movies m ON r.movie_id = m.id
                WHERE r.user_id = ? AND r.is_approved = 1
            ''', (user_id,)).fetchall()

            reviewed_movie_ids = {r['movie_id'] for r in user_reviews}

            # Build user profile from reviews
            user_profile = RecommendationEngine._build_user_profile(
                user, user_reviews
            )

            # Get all movies not yet reviewed
            all_movies = conn.execute('''
                SELECT * FROM movies
                ORDER BY total_user_rating DESC
            ''').fetchall()

            # Score each movie
            scored_movies = []
            for movie in all_movies:
                if movie['id'] in reviewed_movie_ids:
                    continue

                score = RecommendationEngine._calculate_movie_score(
                    movie, user_profile, conn
                )
                scored_movies.append({
                    'movie': dict(movie),
                    'score': score
                })

            # Sort by score and return top N
            scored_movies.sort(key=lambda x: x['score'], reverse=True)
            recommendations = [
                item['movie'] for item in scored_movies[:limit]
            ]

            # If not enough recommendations, pad with popular movies
            if len(recommendations) < limit:
                popular = RecommendationEngine._get_popular_movies(
                    conn, limit - len(recommendations)
                )
                existing_ids = {m['id'] for m in recommendations}
                for movie in popular:
                    if movie['id'] not in existing_ids and \
                       movie['id'] not in reviewed_movie_ids:
                        recommendations.append(movie)
                    if len(recommendations) >= limit:
                        break

            return recommendations
        finally:
            conn.close()

    @staticmethod
    def _build_user_profile(user, reviews):
        """Build a user preference profile from their data."""
        profile = {
            'preferred_genres': set(),
            'preferred_languages': set(),
            'preferred_actors': set(),
            'preferred_directors': set(),
            'avg_rating': 3.0,
            'genre_weights': {},
            'language_weights': {},
        }

        # From user settings
        if user['preferred_genres']:
            for g in user['preferred_genres'].split(','):
                g = g.strip()
                if g:
                    profile['preferred_genres'].add(g)
                    profile['genre_weights'][g] = \
                        profile['genre_weights'].get(g, 0) + 1.0

        if user['preferred_movie_languages']:
            for l in user['preferred_movie_languages'].split(','):
                l = l.strip()
                if l:
                    profile['preferred_languages'].add(l)
                    profile['language_weights'][l] = \
                        profile['language_weights'].get(l, 0) + 1.0

        if user['favorite_actors']:
            for a in user['favorite_actors'].split(','):
                a = a.strip()
                if a:
                    profile['preferred_actors'].add(a)

        # From review history
        if reviews:
            ratings = [r['rating_overall'] for r in reviews]
            profile['avg_rating'] = float(np.mean(ratings))

            for review in reviews:
                # Weight by rating (higher rated = stronger preference)
                weight = review['rating_overall'] / 5.0

                # Genre preferences from reviews
                if review['genre']:
                    for g in review['genre'].split(','):
                        g = g.strip()
                        if g:
                            profile['preferred_genres'].add(g)
                            profile['genre_weights'][g] = \
                                profile['genre_weights'].get(g, 0) + weight

                # Language preferences from reviews
                if review['language']:
                    lang = review['language'].strip()
                    profile['preferred_languages'].add(lang)
                    profile['language_weights'][lang] = \
                        profile['language_weights'].get(lang, 0) + weight

                # Actor preferences from reviews
                if review['actor_names'] and review['rating_overall'] >= 4:
                    for a in review['actor_names'].split(','):
                        a = a.strip()
                        if a:
                            profile['preferred_actors'].add(a)

                # Director preferences from high-rated reviews
                if review['director'] and review['rating_overall'] >= 4:
                    profile['preferred_directors'].add(
                        review['director'].strip()
                    )

        return profile

    @staticmethod
    def _calculate_movie_score(movie, user_profile, conn):
        """Calculate recommendation score for a movie."""
        score = 0.0

        # Genre match (weight: 30%)
        movie_genres = set()
        if movie['genre']:
            movie_genres = {g.strip() for g in movie['genre'].split(',')}

        genre_overlap = movie_genres & user_profile['preferred_genres']
        if genre_overlap:
            genre_score = sum(
                user_profile['genre_weights'].get(g, 1.0)
                for g in genre_overlap
            )
            max_genre_weight = max(
                user_profile['genre_weights'].values()
            ) if user_profile['genre_weights'] else 1.0
            score += (genre_score / max(max_genre_weight, 1.0)) * 30

        # Language match (weight: 20%)
        if movie['language']:
            movie_lang = movie['language'].strip()
            if movie_lang in user_profile['preferred_languages']:
                lang_weight = user_profile['language_weights'].get(
                    movie_lang, 1.0
                )
                max_lang_weight = max(
                    user_profile['language_weights'].values()
                ) if user_profile['language_weights'] else 1.0
                score += (lang_weight / max(max_lang_weight, 1.0)) * 20

        # Actor match (weight: 15%)
        movie_actors = set()
        if movie['actor_names']:
            movie_actors = {
                a.strip() for a in movie['actor_names'].split(',')
            }
        if movie['actress_names']:
            movie_actors.update(
                a.strip() for a in movie['actress_names'].split(',')
            )

        actor_overlap = movie_actors & user_profile['preferred_actors']
        if actor_overlap:
            score += min(len(actor_overlap) * 5, 15)

        # Director match (weight: 10%)
        if movie['director']:
            if movie['director'].strip() in \
               user_profile['preferred_directors']:
                score += 10

        # Movie rating (weight: 15%)
        if movie['total_user_rating']:
            score += (movie['total_user_rating'] / 5.0) * 15

        # Popularity boost (weight: 10%)
        if movie['total_review_count']:
            popularity = min(movie['total_review_count'] / 100.0, 1.0)
            score += popularity * 10

        return round(score, 2)

    @staticmethod
    def _get_popular_movies(conn, limit):
        """Get popular movies as fallback."""
        movies = conn.execute('''
            SELECT * FROM movies
            ORDER BY (total_user_rating * 0.6 +
                     total_review_count * 0.3 +
                     view_count * 0.1) DESC
            LIMIT ?
        ''', (limit,)).fetchall()
        return [dict(m) for m in movies]

    @staticmethod
    def get_similar_movies(movie_id, limit=6):
        """Get movies similar to a given movie."""
        conn = get_db_connection()
        try:
            movie = conn.execute(
                'SELECT * FROM movies WHERE id = ?', (movie_id,)
            ).fetchone()

            if not movie:
                return []

            all_movies = conn.execute(
                'SELECT * FROM movies WHERE id != ?', (movie_id,)
            ).fetchall()

            scored = []
            for other in all_movies:
                sim_score = RecommendationEngine._movie_similarity(
                    dict(movie), dict(other)
                )
                scored.append({
                    'movie': dict(other),
                    'similarity': sim_score
                })

            scored.sort(key=lambda x: x['similarity'], reverse=True)
            return [item['movie'] for item in scored[:limit]]
        finally:
            conn.close()

    @staticmethod
    def _movie_similarity(movie_a, movie_b):
        """Calculate similarity between two movies."""
        score = 0.0

        # Genre similarity (40%)
        genres_a = set(
            g.strip() for g in (movie_a.get('genre', '') or '').split(',')
            if g.strip()
        )
        genres_b = set(
            g.strip() for g in (movie_b.get('genre', '') or '').split(',')
            if g.strip()
        )
        if genres_a and genres_b:
            overlap = len(genres_a & genres_b)
            total = len(genres_a | genres_b)
            score += (overlap / total) * 40 if total > 0 else 0

        # Language match (20%)
        if movie_a.get('language') == movie_b.get('language'):
            score += 20

        # Director match (15%)
        if (movie_a.get('director', '').strip() ==
                movie_b.get('director', '').strip() and
                movie_a.get('director', '').strip()):
            score += 15

        # Cast overlap (15%)
        cast_a = set(
            a.strip()
            for a in (movie_a.get('actor_names', '') or '').split(',')
            if a.strip()
        )
        cast_b = set(
            a.strip()
            for a in (movie_b.get('actor_names', '') or '').split(',')
            if a.strip()
        )
        if cast_a and cast_b:
            cast_overlap = len(cast_a & cast_b)
            cast_total = len(cast_a | cast_b)
            score += (cast_overlap / cast_total) * 15 if cast_total > 0 else 0

        # Rating proximity (10%)
        rating_a = movie_a.get('total_user_rating', 0) or 0
        rating_b = movie_b.get('total_user_rating', 0) or 0
        rating_diff = abs(rating_a - rating_b)
        score += max(0, (5 - rating_diff) / 5) * 10

        return round(score, 2)

    @staticmethod
    def get_genre_based_recommendations(genre, exclude_ids=None, limit=10):
        """Get recommendations based on a specific genre."""
        conn = get_db_connection()
        try:
            exclude_ids = exclude_ids or []
            movies = conn.execute('''
                SELECT * FROM movies
                WHERE genre LIKE ?
                ORDER BY total_user_rating DESC
            ''', (f'%{genre}%',)).fetchall()

            result = [
                dict(m) for m in movies
                if m['id'] not in exclude_ids
            ]
            return result[:limit]
        finally:
            conn.close()