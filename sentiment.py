"""
Sentiment Analysis for Movie Reviews.
Uses keyword-based analysis with numpy for scoring.
Classifies reviews as positive, neutral, or negative.
"""

import numpy as np
import re


class SentimentAnalyzer:

    # Positive words with weights
    POSITIVE_WORDS = {
        'amazing': 2.0, 'awesome': 2.0, 'excellent': 2.0,
        'fantastic': 2.0, 'incredible': 2.0, 'outstanding': 2.0,
        'perfect': 2.5, 'superb': 2.0, 'wonderful': 2.0,
        'brilliant': 2.0, 'masterpiece': 3.0, 'love': 1.5,
        'loved': 1.5, 'great': 1.5, 'good': 1.0, 'nice': 1.0,
        'beautiful': 1.5, 'best': 2.0, 'favorite': 1.5,
        'favourite': 1.5, 'enjoy': 1.0, 'enjoyed': 1.0,
        'entertaining': 1.0, 'fun': 1.0, 'funny': 1.0,
        'hilarious': 1.5, 'impressive': 1.5, 'powerful': 1.5,
        'moving': 1.5, 'touching': 1.5, 'gripping': 1.5,
        'thrilling': 1.5, 'exciting': 1.5, 'recommend': 1.5,
        'recommended': 1.5, 'worth': 1.0, 'must': 1.0,
        'watch': 0.5, 'stellar': 2.0, 'phenomenal': 2.0,
        'captivating': 1.5, 'mesmerizing': 2.0, 'delightful': 1.5,
        'heartwarming': 1.5, 'exceptional': 2.0, 'remarkable': 1.5,
        'flawless': 2.5, 'genius': 2.0, 'legendary': 2.0,
        'iconic': 1.5, 'classic': 1.5, 'epic': 1.5,
        'mind-blowing': 2.0, 'breathtaking': 2.0, 'stunning': 2.0,
        'riveting': 1.5, 'engaging': 1.0, 'compelling': 1.5,
        'immersive': 1.5, 'unforgettable': 2.0, 'top-notch': 2.0,
        'splendid': 1.5, 'marvelous': 1.5, 'superstar': 1.5,
        'blockbuster': 1.0, 'hit': 1.0, 'successful': 1.0,
        'talented': 1.5, 'oscar': 1.5, 'award': 1.0,
        'bhalo': 1.0, 'darun': 2.0, 'sundor': 1.5,
        'opurbo': 2.0, 'adbhut': 2.0, 'oshadharon': 2.5,
        'badhiya': 1.5, 'accha': 1.0, 'bahut': 0.5,
        'zabardast': 2.0, 'kamaal': 2.0, 'shandar': 2.0,
    }

    # Negative words with weights
    NEGATIVE_WORDS = {
        'terrible': -2.0, 'horrible': -2.0, 'awful': -2.0,
        'worst': -2.5, 'bad': -1.0, 'boring': -1.5,
        'waste': -1.5, 'disappointing': -1.5, 'disappointed': -1.5,
        'poor': -1.0, 'weak': -1.0, 'dull': -1.5,
        'slow': -1.0, 'predictable': -1.0, 'overrated': -1.5,
        'mediocre': -1.0, 'forgettable': -1.5, 'hate': -2.0,
        'hated': -2.0, 'dislike': -1.0, 'annoying': -1.5,
        'irritating': -1.5, 'painful': -1.5, 'disaster': -2.0,
        'flop': -2.0, 'trash': -2.0, 'garbage': -2.0,
        'rubbish': -2.0, 'pathetic': -2.0, 'unbearable': -2.0,
        'unwatchable': -2.5, 'cringe': -1.5, 'cringeworthy': -1.5,
        'ridiculous': -1.0, 'absurd': -1.0, 'nonsense': -1.5,
        'stupid': -1.0, 'dumb': -1.0, 'pointless': -1.5,
        'lifeless': -1.5, 'flat': -1.0, 'stale': -1.0,
        'repetitive': -1.0, 'cliche': -1.0, 'unoriginal': -1.0,
        'confusing': -1.0, 'messy': -1.0, 'sloppy': -1.5,
        'overlong': -1.0, 'dragging': -1.0, 'tedious': -1.5,
        'lackluster': -1.5, 'uninspired': -1.5, 'forgettable': -1.5,
        'fail': -1.5, 'failed': -1.5, 'failure': -2.0,
        'kharap': -1.0, 'baje': -1.5, 'bekar': -1.5,
        'ghrina': -2.0, 'boka': -1.0, 'bakwas': -2.0,
        'faltu': -1.5, 'ghatia': -2.0, 'wahiyat': -2.0,
    }

    # Negation words that flip sentiment
    NEGATION_WORDS = {
        'not', 'no', 'never', 'neither', 'nobody', 'nothing',
        'nowhere', 'nor', "n't", "don't", "doesn't", "didn't",
        "won't", "wouldn't", "couldn't", "shouldn't", "isn't",
        "aren't", "wasn't", "weren't", "haven't", "hasn't",
        "hadn't", "can't", "cannot", 'na', 'noi', 'nahi', 'nahin',
        'mat', 'kono na', 'hobe na'
    }

    # Intensifier words
    INTENSIFIERS = {
        'very': 1.5, 'really': 1.5, 'extremely': 2.0,
        'absolutely': 2.0, 'totally': 1.5, 'completely': 1.5,
        'highly': 1.5, 'incredibly': 2.0, 'remarkably': 1.5,
        'so': 1.3, 'too': 1.3, 'quite': 1.2,
        'pretty': 1.2, 'super': 1.5, 'ultra': 1.5,
        'mega': 1.5, 'khub': 1.5, 'onek': 1.5,
        'bohut': 1.5, 'ati': 1.5,
    }

    @staticmethod
    def preprocess_text(text):
        """Clean and tokenize text."""
        text = text.lower().strip()
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\'-]', ' ', text)
        # Split into words
        words = text.split()
        return words

    @staticmethod
    def analyze(text, rating=None):
        """
        Analyze sentiment of review text.
        Returns: 'positive', 'neutral', or 'negative'
        Also returns confidence score.
        """
        if not text or len(text.strip()) < 3:
            # If no text, use rating only
            if rating is not None:
                if rating >= 4:
                    return 'positive', 0.7
                elif rating <= 2:
                    return 'negative', 0.7
                else:
                    return 'neutral', 0.5
            return 'neutral', 0.3

        words = SentimentAnalyzer.preprocess_text(text)
        scores = []
        i = 0

        while i < len(words):
            word = words[i]
            is_negated = False
            intensifier = 1.0

            # Check for negation in previous words
            if i > 0 and words[i - 1] in SentimentAnalyzer.NEGATION_WORDS:
                is_negated = True
            if i > 1 and words[i - 2] in SentimentAnalyzer.NEGATION_WORDS:
                is_negated = True

            # Check for intensifier in previous word
            if i > 0 and words[i - 1] in SentimentAnalyzer.INTENSIFIERS:
                intensifier = SentimentAnalyzer.INTENSIFIERS[words[i - 1]]

            # Check positive words
            if word in SentimentAnalyzer.POSITIVE_WORDS:
                score = SentimentAnalyzer.POSITIVE_WORDS[word] * intensifier
                if is_negated:
                    score = -score * 0.75  # Negation reduces intensity
                scores.append(score)

            # Check negative words
            elif word in SentimentAnalyzer.NEGATIVE_WORDS:
                score = SentimentAnalyzer.NEGATIVE_WORDS[word] * intensifier
                if is_negated:
                    score = -score * 0.75
                scores.append(score)

            i += 1

        if not scores:
            # No sentiment words found, use rating if available
            if rating is not None:
                if rating >= 4:
                    return 'positive', 0.5
                elif rating <= 2:
                    return 'negative', 0.5
                else:
                    return 'neutral', 0.4
            return 'neutral', 0.3

        # Use numpy for calculations
        scores_array = np.array(scores)
        total_score = np.sum(scores_array)
        avg_score = np.mean(scores_array)
        std_score = np.std(scores_array) if len(scores_array) > 1 else 0

        # Factor in rating if provided
        if rating is not None:
            rating_score = (rating - 3) * 1.5  # -3 to +3
            total_score = total_score * 0.6 + rating_score * 0.4

        # Determine sentiment
        if total_score > 1.0:
            confidence = min(1.0, abs(total_score) / 5.0)
            return 'positive', round(confidence, 2)
        elif total_score < -1.0:
            confidence = min(1.0, abs(total_score) / 5.0)
            return 'negative', round(confidence, 2)
        else:
            confidence = 1.0 - min(1.0, abs(total_score) / 2.0)
            return 'neutral', round(confidence, 2)

    @staticmethod
    def get_emoji(sentiment):
        """Get emoji for sentiment."""
        emojis = {
            'positive': '😊',
            'neutral': '😐',
            'negative': '😠'
        }
        return emojis.get(sentiment, '😐')

    @staticmethod
    def batch_analyze(reviews):
        """Analyze sentiment for multiple reviews at once."""
        results = []
        for review in reviews:
            text = review.get('review_text', '')
            rating = review.get('rating_overall')
            sentiment, confidence = SentimentAnalyzer.analyze(text, rating)
            results.append({
                'review_id': review.get('id'),
                'sentiment': sentiment,
                'confidence': confidence,
                'emoji': SentimentAnalyzer.get_emoji(sentiment)
            })
        return results

    @staticmethod
    def get_movie_sentiment_summary(reviews):
        """Get sentiment summary for a movie's reviews."""
        if not reviews:
            return {
                'positive': 0, 'neutral': 0, 'negative': 0,
                'total': 0, 'positive_pct': 0,
                'neutral_pct': 0, 'negative_pct': 0
            }

        sentiments = {'positive': 0, 'neutral': 0, 'negative': 0}
        for review in reviews:
            sent = review.get('sentiment', 'neutral')
            if sent in sentiments:
                sentiments[sent] += 1

        total = sum(sentiments.values())
        return {
            'positive': sentiments['positive'],
            'neutral': sentiments['neutral'],
            'negative': sentiments['negative'],
            'total': total,
            'positive_pct': round(
                (sentiments['positive'] / total * 100) if total > 0 else 0, 1
            ),
            'neutral_pct': round(
                (sentiments['neutral'] / total * 100) if total > 0 else 0, 1
            ),
            'negative_pct': round(
                (sentiments['negative'] / total * 100) if total > 0 else 0, 1
            ),
        }