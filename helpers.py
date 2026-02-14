"""
General Helper Functions.
Validation, formatting, password strength, and misc utilities.
"""

import re
import os
import secrets
from datetime import datetime
from werkzeug.utils import secure_filename
from config import Config


class Helpers:

    @staticmethod
    def validate_password(password):
        """
        Validate password strength.
        Returns (is_valid, list_of_issues)
        """
        issues = []

        if len(password) < Config.PASSWORD_MIN_LENGTH:
            issues.append(
                f'Must be at least {Config.PASSWORD_MIN_LENGTH} characters'
            )

        if Config.PASSWORD_REQUIRE_UPPER and not re.search(r'[A-Z]', password):
            issues.append('Must contain at least one uppercase letter')

        if Config.PASSWORD_REQUIRE_LOWER and not re.search(r'[a-z]', password):
            issues.append('Must contain at least one lowercase letter')

        if Config.PASSWORD_REQUIRE_DIGIT and not re.search(r'\d', password):
            issues.append('Must contain at least one number')

        if Config.PASSWORD_REQUIRE_SPECIAL and not re.search(
                r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\\/~`]', password):
            issues.append('Must contain at least one special character')

        return len(issues) == 0, issues

    @staticmethod
    def get_password_strength(password):
        """
        Calculate password strength score (0-100).
        Returns (score, label, color)
        """
        score = 0

        # Length
        if len(password) >= 8:
            score += 20
        if len(password) >= 12:
            score += 10
        if len(password) >= 16:
            score += 10

        # Character variety
        if re.search(r'[a-z]', password):
            score += 10
        if re.search(r'[A-Z]', password):
            score += 15
        if re.search(r'\d', password):
            score += 15
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            score += 20

        # No common patterns
        common_patterns = [
            'password', '123456', 'qwerty', 'abc123',
            'letmein', 'admin', 'welcome'
        ]
        if not any(p in password.lower() for p in common_patterns):
            score = score  # No penalty
        else:
            score = max(score - 30, 0)

        # Determine label and color
        if score >= 80:
            return score, 'Strong', '#28a745'
        elif score >= 60:
            return score, 'Good', '#17a2b8'
        elif score >= 40:
            return score, 'Fair', '#ffc107'
        else:
            return score, 'Weak', '#dc3545'

    @staticmethod
    def validate_email(email):
        """Validate email format."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    @staticmethod
    def validate_phone(phone):
        """Validate phone number format."""
        # Accept various formats: +91XXXXXXXXXX, 91XXXXXXXXXX, XXXXXXXXXX
        cleaned = re.sub(r'[\s\-\(\)\+]', '', phone)
        if len(cleaned) >= 10 and len(cleaned) <= 15 and cleaned.isdigit():
            return True
        return False

    @staticmethod
    def validate_username(username):
        """
        Validate username.
        Returns (is_valid, message)
        """
        if len(username) < 3:
            return False, 'Username must be at least 3 characters'
        if len(username) > 30:
            return False, 'Username must be less than 30 characters'
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False, 'Username can only contain letters, numbers, and underscores'
        if username.lower() in ['admin', 'administrator', 'root',
                                 'moderator', 'mod', 'marked5']:
            return False, 'This username is reserved'
        return True, 'Valid'

    @staticmethod
    def save_uploaded_file(file, upload_type='poster'):
        """
        Save uploaded file to appropriate directory.
        Returns filename or None on error.
        """
        if not file:
            return None

        filename = secure_filename(file.filename)
        if not filename:
            return None

        # Get file extension
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''

        # Check allowed extensions
        if upload_type in ('avatar', 'poster'):
            if ext not in Config.ALLOWED_IMAGE_EXTENSIONS:
                return None
        elif upload_type == 'report':
            if ext not in Config.ALLOWED_REPORT_EXTENSIONS:
                return None

        # Generate unique filename
        unique_name = f"{secrets.token_hex(8)}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}"

        # Determine save directory
        if upload_type == 'poster':
            save_dir = Config.UPLOAD_FOLDER_POSTERS
        elif upload_type == 'avatar':
            save_dir = Config.UPLOAD_FOLDER_AVATARS
        elif upload_type == 'report':
            save_dir = Config.UPLOAD_FOLDER_REPORTS
        else:
            return None

        os.makedirs(save_dir, exist_ok=True)
        filepath = os.path.join(save_dir, unique_name)

        try:
            file.save(filepath)
            return unique_name
        except Exception:
            return None

    @staticmethod
    def format_date(date_str, format_type='full'):
        """Format date string for display."""
        try:
            if isinstance(date_str, str):
                dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
            else:
                dt = date_str

            if format_type == 'full':
                return dt.strftime('%B %d, %Y at %I:%M %p')
            elif format_type == 'date':
                return dt.strftime('%B %d, %Y')
            elif format_type == 'short':
                return dt.strftime('%b %d, %Y')
            elif format_type == 'time':
                return dt.strftime('%I:%M %p')
            elif format_type == 'relative':
                return Helpers._relative_time(dt)
            else:
                return dt.strftime('%Y-%m-%d')
        except (ValueError, TypeError):
            return str(date_str)

    @staticmethod
    def _relative_time(dt):
        """Get relative time string (e.g., '2 hours ago')."""
        now = datetime.now()
        diff = now - dt

        seconds = diff.total_seconds()
        if seconds < 60:
            return 'Just now'
        elif seconds < 3600:
            minutes = int(seconds // 60)
            return f'{minutes} minute{"s" if minutes != 1 else ""} ago'
        elif seconds < 86400:
            hours = int(seconds // 3600)
            return f'{hours} hour{"s" if hours != 1 else ""} ago'
        elif seconds < 604800:
            days = int(seconds // 86400)
            return f'{days} day{"s" if days != 1 else ""} ago'
        elif seconds < 2592000:
            weeks = int(seconds // 604800)
            return f'{weeks} week{"s" if weeks != 1 else ""} ago'
        elif seconds < 31536000:
            months = int(seconds // 2592000)
            return f'{months} month{"s" if months != 1 else ""} ago'
        else:
            years = int(seconds // 31536000)
            return f'{years} year{"s" if years != 1 else ""} ago'

    @staticmethod
    def truncate_text(text, max_length=100):
        """Truncate text with ellipsis."""
        if not text:
            return ''
        if len(text) <= max_length:
            return text
        return text[:max_length].rsplit(' ', 1)[0] + '...'

    @staticmethod
    def generate_star_display(rating, max_stars=5):
        """Generate star display data for templates."""
        rating = float(rating) if rating else 0
        full_stars = int(rating)
        has_half = (rating - full_stars) >= 0.3
        empty_stars = max_stars - full_stars - (1 if has_half else 0)

        return {
            'full': full_stars,
            'half': 1 if has_half else 0,
            'empty': max(0, empty_stars),
            'rating': round(rating, 1),
            'max': max_stars
        }

    @staticmethod
    def paginate_info(total, page, per_page):
        """Calculate pagination info."""
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = max(1, min(page, total_pages))

        start = (page - 1) * per_page + 1
        end = min(page * per_page, total)

        # Generate page numbers for display
        if total_pages <= 7:
            pages = list(range(1, total_pages + 1))
        else:
            if page <= 4:
                pages = list(range(1, 6)) + ['...', total_pages]
            elif page >= total_pages - 3:
                pages = [1, '...'] + list(
                    range(total_pages - 4, total_pages + 1)
                )
            else:
                pages = [1, '...'] + list(
                    range(page - 1, page + 2)
                ) + ['...', total_pages]

        return {
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages,
            'start': start,
            'end': end,
            'has_prev': page > 1,
            'has_next': page < total_pages,
            'prev_page': page - 1,
            'next_page': page + 1,
            'pages': pages
        }

    @staticmethod
    def format_number(num):
        """Format number with K/M suffix."""
        if not num:
            return '0'
        num = int(num)
        if num >= 1000000:
            return f'{num / 1000000:.1f}M'
        elif num >= 1000:
            return f'{num / 1000:.1f}K'
        return str(num)

    @staticmethod
    def get_year_range():
        """Get year range for movie filter."""
        current_year = datetime.now().year
        return list(range(current_year, 1900, -1))

    @staticmethod
    def sanitize_html(text):
        """Basic HTML sanitization."""
        if not text:
            return ''
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Replace HTML entities
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&#x27;')
        return text

    @staticmethod
    def is_valid_image(filename):
        """Check if file is a valid image."""
        if not filename:
            return False
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        return ext in Config.ALLOWED_IMAGE_EXTENSIONS

    @staticmethod
    def get_admin_search_trigger():
        """Get the admin panel search trigger word."""
        return Config.ADMIN_SEARCH_TRIGGER.lower()