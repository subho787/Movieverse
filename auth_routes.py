"""
Authentication Routes: Login, Signup, Forgot Password, Reset Password, Logout.
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, jsonify)
from models.user_model import UserModel
from utils.helpers import Helpers
from config import Config

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page and authentication."""
    if session.get('user_id'):
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '').strip()

        if not identifier or not password:
            flash('Please fill in all fields.', 'error')
            return render_template('auth/login.html')

        user = UserModel.authenticate(identifier, password)

        if user:
            if user['is_banned']:
                flash('This account has been banned.', 'error')
                return render_template('auth/login.html')

            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['avatar'] = user['avatar']
            session['badge_type'] = user['badge_type']
            session['website_language'] = user['website_language'] or 'English'
            session['onboarding_complete'] = user['onboarding_complete']
            session.permanent = True

            flash(f'Welcome back, {user["full_name"]}!', 'success')

            # Check if onboarding is complete
            if not user['onboarding_complete']:
                return redirect(url_for('auth.onboarding'))

            next_page = request.args.get('next', url_for('main.index'))
            return redirect(next_page)
        else:
            flash('Invalid credentials. Please try again.', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup / Registration page."""
    if session.get('user_id'):
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        full_name = request.form.get('full_name', '').strip()
        gender = request.form.get('gender', '').strip()
        age = request.form.get('age', '0').strip()
        cookies_accepted = 1 if request.form.get('cookies_accepted') else 0

        # Validations
        errors = []

        # Username validation
        is_valid_user, user_msg = Helpers.validate_username(username)
        if not is_valid_user:
            errors.append(user_msg)

        # Email validation
        if not Helpers.validate_email(email):
            errors.append('Please enter a valid email address.')

        # Phone validation
        if not Helpers.validate_phone(phone):
            errors.append('Please enter a valid phone number.')

        # Password validation
        if password != confirm_password:
            errors.append('Passwords do not match.')

        is_valid_pass, pass_issues = Helpers.validate_password(password)
        if not is_valid_pass:
            for issue in pass_issues:
                errors.append(f'Password: {issue}')

        # Name validation
        if not full_name or len(full_name) < 2:
            errors.append('Please enter your full name.')

        # Gender validation
        if gender not in ['Male', 'Female', 'Other']:
            errors.append('Please select a valid gender.')

        # Age validation
        try:
            age = int(age)
            if age < 13 or age > 120:
                errors.append('Age must be between 13 and 120.')
        except ValueError:
            errors.append('Please enter a valid age.')

        # Cookies
        if not cookies_accepted:
            errors.append('You must accept the cookies policy.')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('auth/signup.html',
                                   form_data=request.form)

        # Create user
        result = UserModel.create_user(
            username=username,
            email=email,
            phone=phone,
            password=password,
            full_name=full_name,
            gender=gender,
            age=age,
            cookies_accepted=cookies_accepted
        )

        if isinstance(result, int):
            # Success - auto login
            session['user_id'] = result
            session['username'] = username
            session['full_name'] = full_name
            session['avatar'] = 'default_avatar.png'
            session['badge_type'] = 'none'
            session['website_language'] = 'English'
            session['onboarding_complete'] = 0
            session.permanent = True

            flash('Account created successfully! Let\'s set up your preferences.', 'success')
            return redirect(url_for('auth.onboarding'))
        elif result == 'username_exists':
            flash('This username is already taken. Please choose another.', 'error')
        elif result == 'email_exists':
            flash('An account with this email already exists.', 'error')
        elif result == 'phone_exists':
            flash('An account with this phone number already exists.', 'error')
        else:
            flash('Something went wrong. Please try again.', 'error')

        return render_template('auth/signup.html', form_data=request.form)

    return render_template('auth/signup.html', form_data={})


@auth_bp.route('/logout')
def logout():
    """Logout user."""
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('main.index'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Forgot password - generate reset token."""
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()

        if not identifier:
            flash('Please enter your email, username, or phone number.', 'error')
            return render_template('auth/forgot_password.html')

        # Find user
        user = None
        if Helpers.validate_email(identifier):
            user = UserModel.get_user_by_email(identifier)
        else:
            user = UserModel.get_user_by_username(identifier)
            if not user:
                # Try phone
                from database import get_db_connection
                conn = get_db_connection()
                try:
                    found = conn.execute(
                        'SELECT * FROM users WHERE phone = ?',
                        (identifier,)
                    ).fetchone()
                    if found:
                        user = dict(found)
                finally:
                    conn.close()

        if user:
            token = UserModel.create_password_reset_token(user['id'])
            # In production, send email. Here we show the token directly.
            flash(f'Password reset link: /reset-password/{token}', 'info')
            return render_template('auth/forgot_password.html',
                                   reset_token=token,
                                   user_email=user['email'])
        else:
            flash('No account found with that information.', 'error')

    return render_template('auth/forgot_password.html')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Reset password using token."""
    token_data = UserModel.validate_reset_token(token)
    if not token_data:
        flash('Invalid or expired reset link. Please try again.', 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if new_password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/reset_password.html', token=token)

        is_valid, issues = Helpers.validate_password(new_password)
        if not is_valid:
            for issue in issues:
                flash(f'Password: {issue}', 'error')
            return render_template('auth/reset_password.html', token=token)

        UserModel.update_password(token_data['user_id'], new_password)
        UserModel.use_reset_token(token)

        flash('Password reset successfully! Please login with your new password.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', token=token)


@auth_bp.route('/onboarding', methods=['GET', 'POST'])
def onboarding():
    """Onboarding steps for new users."""
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))

    user = UserModel.get_user_by_id(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('auth.login'))

    # If already completed onboarding, redirect to home
    if user['onboarding_complete']:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        step = request.form.get('step', '1')

        if step == 'complete':
            website_language = request.form.get('website_language', 'English')
            favorite_actors = request.form.get('favorite_actors', '')
            preferred_movie_languages = request.form.get(
                'preferred_movie_languages', 'English'
            )
            preferred_genres = request.form.get('preferred_genres', '')

            UserModel.update_profile(
                session['user_id'],
                website_language=website_language,
                favorite_actors=favorite_actors,
                preferred_movie_languages=preferred_movie_languages,
                preferred_genres=preferred_genres,
                onboarding_complete=1
            )

            session['website_language'] = website_language
            session['onboarding_complete'] = 1

            flash('Preferences saved! Enjoy MovieVerse!', 'success')
            return redirect(url_for('main.index'))

    # Load translations for current language
    import json
    translations_path = 'data/translations.json'
    try:
        with open(translations_path, 'r', encoding='utf-8') as f:
            all_translations = json.load(f)
    except FileNotFoundError:
        all_translations = {}

    return render_template('onboarding/step1_language.html',
                           config=Config,
                           translations=all_translations)


@auth_bp.route('/check-username', methods=['POST'])
def check_username():
    """AJAX endpoint to check username availability."""
    username = request.json.get('username', '').strip()
    if not username:
        return jsonify({'available': False, 'message': 'Username is required'})

    is_valid, msg = Helpers.validate_username(username)
    if not is_valid:
        return jsonify({'available': False, 'message': msg})

    exists = UserModel.check_username_exists(username)
    if exists:
        return jsonify({
            'available': False,
            'message': 'Username is already taken'
        })

    return jsonify({'available': True, 'message': 'Username is available'})


@auth_bp.route('/check-email', methods=['POST'])
def check_email():
    """AJAX endpoint to check email availability."""
    email = request.json.get('email', '').strip()
    if not email or not Helpers.validate_email(email):
        return jsonify({'available': False, 'message': 'Invalid email'})

    exists = UserModel.check_email_exists(email)
    if exists:
        return jsonify({
            'available': False,
            'message': 'Email is already registered'
        })

    return jsonify({'available': True, 'message': 'Email is available'})


@auth_bp.route('/password-strength', methods=['POST'])
def password_strength():
    """AJAX endpoint to check password strength."""
    password = request.json.get('password', '')
    score, label, color = Helpers.get_password_strength(password)
    is_valid, issues = Helpers.validate_password(password)

    return jsonify({
        'score': score,
        'label': label,
        'color': color,
        'is_valid': is_valid,
        'issues': issues
    })