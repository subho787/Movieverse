"""
Profanity Filter for Review Moderation.
Auto-rejects reviews containing extreme profanity, sexual, or threat words.
Allows mild words to pass through.
"""

import json
import os
import re
from config import Config


class ProfanityFilter:

    _instance = None
    _profanity_data = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._load_profanity_data()
        return cls._instance

    @classmethod
    def _load_profanity_data(cls):
        """Load profanity word lists from JSON file."""
        json_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'data', 'profanity_words.json'
        )
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                cls._profanity_data = json.load(f)
        except FileNotFoundError:
            cls._profanity_data = {
                'extreme_words': [],
                'sexual_words': [],
                'threat_words': [],
                'allowed_mild_words': []
            }

    @staticmethod
    def get_instance():
        """Get singleton instance."""
        return ProfanityFilter()

    def check_text(self, text):
        """
        Check text for profanity.
        Returns dict with:
            - is_clean: bool
            - is_rejected: bool (only for extreme content)
            - flagged_words: list of found bad words
            - rejection_reason: str
            - severity: 'clean', 'mild', 'extreme', 'sexual', 'threat'
        """
        if not text:
            return {
                'is_clean': True,
                'is_rejected': False,
                'flagged_words': [],
                'rejection_reason': '',
                'severity': 'clean'
            }

        text_lower = text.lower().strip()
        # Remove extra spaces and common obfuscation
        text_cleaned = re.sub(r'\s+', ' ', text_lower)
        # Handle common letter substitutions
        text_deobfuscated = self._deobfuscate(text_cleaned)

        flagged_words = []
        severity = 'clean'
        is_rejected = False
        rejection_reason = ''

        # Check extreme words (auto-reject)
        for word in self._profanity_data.get('extreme_words', []):
            pattern = r'\b' + re.escape(word.lower()) + r'\b'
            if (re.search(pattern, text_lower) or
                    re.search(pattern, text_deobfuscated)):
                flagged_words.append(word)
                severity = 'extreme'
                is_rejected = True

        # Check sexual words (auto-reject)
        if not is_rejected:
            for word in self._profanity_data.get('sexual_words', []):
                pattern = r'\b' + re.escape(word.lower()) + r'\b'
                if (re.search(pattern, text_lower) or
                        re.search(pattern, text_deobfuscated)):
                    flagged_words.append(word)
                    severity = 'sexual'
                    is_rejected = True

        # Check threat words (auto-reject)
        if not is_rejected:
            for phrase in self._profanity_data.get('threat_words', []):
                if (phrase.lower() in text_lower or
                        phrase.lower() in text_deobfuscated):
                    flagged_words.append(phrase)
                    severity = 'threat'
                    is_rejected = True

        # Build rejection reason
        if is_rejected:
            rejection_reason = (
                f"Auto-rejected: Found inappropriate content - "
                f"[{', '.join(flagged_words)}]. "
                f"Severity: {severity}. "
                f"Please remove the highlighted words and resubmit."
            )

        return {
            'is_clean': len(flagged_words) == 0,
            'is_rejected': is_rejected,
            'flagged_words': flagged_words,
            'rejection_reason': rejection_reason,
            'severity': severity
        }

    def _deobfuscate(self, text):
        """Remove common obfuscation patterns."""
        replacements = {
            '@': 'a', '0': 'o', '1': 'i', '3': 'e',
            '$': 's', '5': 's', '7': 't', '!': 'i',
            '*': '', '.': '', '_': '', '-': '',
        }
        result = text
        for old, new in replacements.items():
            result = result.replace(old, new)
        return result

    def censor_text(self, text):
        """Censor profanity in text by replacing with asterisks."""
        if not text:
            return text

        censored = text
        text_lower = text.lower()

        all_bad_words = (
            self._profanity_data.get('extreme_words', []) +
            self._profanity_data.get('sexual_words', [])
        )

        for word in all_bad_words:
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            replacement = word[0] + '*' * (len(word) - 2) + word[-1] \
                if len(word) > 2 else '*' * len(word)
            censored = pattern.sub(replacement, censored)

        return censored

    def get_flagged_word_highlight(self, text, flagged_words):
        """Return text with flagged words wrapped in highlight markers."""
        if not flagged_words:
            return text

        highlighted = text
        for word in flagged_words:
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            highlighted = pattern.sub(
                f'<span class="flagged-word">{word}</span>',
                highlighted
            )
        return highlighted

    def is_review_acceptable(self, review_text):
        """
        Quick check if a review is acceptable.
        Returns (bool, str) - (is_ok, reason)
        """
        result = self.check_text(review_text)
        if result['is_rejected']:
            return False, result['rejection_reason']
        return True, ''

    @classmethod
    def reload_data(cls):
        """Reload profanity data from file."""
        cls._load_profanity_data()