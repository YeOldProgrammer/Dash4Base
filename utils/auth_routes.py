from flask import Blueprint, request, redirect, url_for, flash, render_template_string
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime, timezone
import logging
from .db_models import User, AccessLog
from .extensions import db
from .email_utils import send_confirmation_email, send_password_reset_email, send_account_attempt_email
import uuid
import logging

LOGGER = logging.getLogger('auth-routes')

auth_bp = Blueprint('auth', __name__)

REGISTER_TEMPLATE = '''
    {% extends "base_auth.html" %}
    {% block content %}
    <h2>Register</h2>
    <form method="post" onsubmit="document.getElementById('register-btn').disabled = true;">
        <div class="mb-3">
            <label for="username" class="form-label">Username</label>
            <input type="text" class="form-control" id="username" name="username" required value="{{ request.form.username }}">
        </div>
        <div class="mb-3">
            <label for="email" class="form-label">Email</label>
            <input type="email" class="form-control" id="email" name="email" required value="{{ request.form.email }}">
        </div>
        <div class="mb-3">
            <label for="password" class="form-label">Password</label>
            <input type="password" class="form-control" id="password" name="password" required>
        </div>
        <div class="mb-3">
            <label for="confirm_password" class="form-label">Confirm Password</label>
            <input type="password" class="form-control" id="confirm_password" name="confirm_password" required>
        </div>
        <button type="submit" id="register-btn" class="btn btn-primary">Register</button>
    </form>
    <p class="mt-3">Already have an account? <a href="/login">Login</a></p>
    {% endblock %}
'''

LOGIN_TEMPLATE = '''
    {% extends "base_auth.html" %}
    {% block content %}
    <h2>Login</h2>
    <form method="post" onsubmit="document.getElementById('login-btn').disabled = true;">
        <div class="mb-3">
            <label for="username" class="form-label">Username</label>
            <input type="text" class="form-control" id="username" name="username" required value="{{ request.form.username }}">
        </div>
        <div class="mb-3">
            <label for="password" class="form-label">Password</label>
            <input type="password" class="form-control" id="password" name="password" required>
        </div>
        <button type="submit" id="login-btn" class="btn btn-primary">Login</button>
    </form>
    <p class="mt-3">Don't have an account? <a href="/register">Register</a></p>
    <p>Forgot Password? <a href="/reset_password_request">Reset Password</a></p>
    {% endblock %}
'''

RESET_PASSWORD_REQUEST_TEMPLATE = '''
    {% extends "base_auth.html" %}
    {% block content %}
    <h2>Reset Password</h2>
    <form method="post" onsubmit="document.getElementById('reset-request-btn').disabled = true;">
        <div class="mb-3">
            <label for="email" class="form-label">Email</label>
            <input type="email" class="form-control" id="email" name="email" required>
        </div>
        <button type="submit" id="reset-request-btn" class="btn btn-primary">Request Password Reset</button>
    </form>
    {% endblock %}
'''

RESET_PASSWORD_TEMPLATE = '''
    {% extends "base_auth.html" %}
    {% block content %}
    <h2>Reset Password</h2>
    <form method="post" onsubmit="document.getElementById('reset-btn').disabled = true;">
        <div class="mb-3">
            <label for="password" class="form-label">New Password</label>
            <input type="password" class="form-control" id="password" name="password" required>
        </div>
        <div class="mb-3">
            <label for="confirm_password" class="form-label">Confirm New Password</label>
            <input type="password" class="form-control" id="confirm_password" name="confirm_password" required>
        </div>
        <button type="submit" id="reset-btn" class="btn btn-primary">Reset Password</button>
    </form>
    {% endblock %}
'''

def validate_password_strength(password):
    if isinstance(password, str) is False:
        return "Password is not a string"

    if len(password) < 8:
        return "Password is not at least 8 characters long"

    return None

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = 'unknown user'
        username = 'unknown username'
        try:
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')

            if password != confirm_password:
                flash('Passwords do not match.')
                LOGGER.warning(f"Unable to register user - username '{username}' ({email}) passwords do not match")
                return render_template_string(REGISTER_TEMPLATE)

            # Check if email exists
            existing_user_email = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()

            if existing_user_email:
                if not existing_user_email.confirmed:
                    # If user exists but not confirmed, resend confirmation email and invalidate old token
                    existing_user_email.security_token = str(uuid.uuid4())
                    existing_user_email.set_password(password)
                    db.session.commit()
                    
                    if send_confirmation_email(existing_user_email):
                        LOGGER.info(f"Confirmation Mail Re-Sent to '{existing_user_email.username}' "
                                    f"({existing_user_email.email}) (link previously sent but not confirmed)")
                        flash('A new confirmation email has been sent. Please check your inbox.', 'success')
                    else:
                        flash('Failed to send confirmation email.', 'warning')
                        LOGGER.warning("Confirmation Mail failed to be Re-Sent to "
                                       f"'{existing_user_email.username}' ({existing_user_email.email})")
                    return redirect('/login')
                else:
                    # Send email that account is being attempted to be used
                    # send_account_attempt_email(email)
                    # flash('Registration successful. Existing E-mail.  Please check your email for confirmation.', 'success') # Don't reveal user exists
                    # return redirect('/login')
                    flash('E-Mail already in use')
                    LOGGER.info(
                        f"Confirmation Mail Re-Sent to {existing_user_email.username} ({existing_user_email.email})")
                    return render_template_string(REGISTER_TEMPLATE)

            if db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none():
                flash('Username already exists')
                LOGGER.warning(f"Unable to register user - username '{username}' ({email}) already exists")
                return render_template_string(REGISTER_TEMPLATE)

            # Password strength check (basic)
            password_issue = validate_password_strength(password)
            if password_issue:
                 flash(password_issue)
                 LOGGER.warning(f"Unable to register user - username '{username}' ({email}) reason={password_issue}")
                 return render_template_string(REGISTER_TEMPLATE)

            user = User(username=username, email=email)
            user.set_password(password)
            user.create_request_sent = True
            db.session.add(user)
            db.session.commit()

            # Send confirmation email
            if send_confirmation_email(user):
                flash('A confirmation email has been sent via email.', 'success')
                LOGGER.info(f"Confirmation Mail Sent to '{username}' ({email})")
            else:
                flash('Registration successful but failed to send confirmation email.', 'warning')
                LOGGER.warning(f"Confirmation Mail failed to be Sent to '{username}' ({email})")

            return redirect('/login')

        except Exception as exception_obj:
            flash('Registration failed', 'warning')
            logging.error(f"Register failed user='{username}' error={exception_obj}",
                          extra={'user': user, 'username': username}, exc_info=True)

    return render_template_string(REGISTER_TEMPLATE)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = 'unknown user'
        username = 'unknown username'
        try:
            username = request.form.get('username')
            password = request.form.get('password')
            user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()

            if user and user.check_password(password):
                if not user.confirmed:
                    flash('Please confirm your account via the email sent to you before logging in.', 'warning')
                    return render_template_string(LOGIN_TEMPLATE, request=request)

                login_user(user)
                user.last_login = datetime.now(timezone.utc)
                db.session.commit()

                logging.info(f"User {username} logged in", extra={'user': username})

                # Log to DB
                access_log = AccessLog(user_id=user.id, username=user.username, action='login', ip_address=request.remote_addr, success=True)
                db.session.add(access_log)
                db.session.commit()

                return redirect('/')
            else:
                flash('Invalid username or password')
                # Log failed attempt
                if user:
                    user.last_failed_login = datetime.now(timezone.utc)
                    db.session.commit()
                    access_log = AccessLog(user_id=user.id, username=user.username, action='login_failed', ip_address=request.remote_addr, success=False)
                else:
                    access_log = AccessLog(username=username, action='login_failed', ip_address=request.remote_addr, success=False)

                db.session.add(access_log)
                db.session.commit()

        except Exception as exception_obj:
            flash('Login failed', 'warning')
            logging.error(f"Login failed user='{username}' error={exception_obj}",
                          extra={'user': user, 'username': username}, exc_info=True)

    return render_template_string(LOGIN_TEMPLATE)

@auth_bp.route('/logout')
@login_required
def logout():
    username = current_user.username
    user_id = current_user.id
    logout_user()
    logging.info(f"User {username} logged out", extra={'user': username})
    
    # Log to DB
    access_log = AccessLog(user_id=user_id, username=username, action='logout', ip_address=request.remote_addr, success=True)
    db.session.add(access_log)
    db.session.commit()
    
    return redirect('/login')

@auth_bp.route('/confirm/<token>')
def confirm_email(token):
    try:
        user = User.verify_confirmation_token(token)
        if not user:
            return redirect('/invalid-or-expired-registration-link') # Redirect to home or login if invalid

        if user.confirmed:
            flash('Account already confirmed. Please login.', 'success')
        else:
            try:
                user.confirmed = True
                user.confirmed_on = datetime.now(timezone.utc)
                db.session.add(user)
                db.session.commit()
                flash('You have confirmed your account. Thanks!', 'success')

            except Exception as exception_obj:
                flash('Confirmation add failed', 'warning')
                logging.error(f"Confirmation failed to add user='{user}' error={exception_obj}",
                              extra={'user': user}, exc_info=True)

    except Exception as exception_obj:
        flash('Confirmation lookup failed', 'warning')
        logging.error(f"Confirmation lookup failed error={exception_obj}", extra={'token': token}, exc_info=True)

    return redirect('/login')

@auth_bp.route('/reset_password_request', methods=['GET', 'POST'])
def reset_password_request():
    if current_user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        user = 'unknown user'
        try:
            email = request.form.get('email')
            user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
            if user:
                # Invalidate old tokens by rotating security token
                user.security_token = str(uuid.uuid4())
                db.session.commit()
                
                send_password_reset_email(user)
                user.last_password_reset_request = datetime.now(timezone.utc)
                db.session.commit()
                LOGGER.info(f"Password reset request sent - username '{user.username}' ({user.email})")
            else:
                LOGGER.warning(f"Password reset request failed - email not found '{email}'")

            flash('Check your email for the instructions to reset your password')
            return redirect('/login')

        except Exception as exception_obj:
            flash('Password reset failed', 'warning')
            logging.error(f"Password reset failed user='{user}' error={exception_obj}", extra={'user': user},
                          exc_info=True)

    return render_template_string(RESET_PASSWORD_REQUEST_TEMPLATE)

@auth_bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        LOGGER.warning(f"Unable to reset password - username '{current_user}' reason=user is not authenticated")
        return redirect('/')

    user = User.verify_reset_password_token(token)
    if not user:
        LOGGER.warning(f"Unable to reset password - reason=old or invalid token '{token}'")
        return redirect('/invalid-or-expired-password-reset-link')

    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.')
            LOGGER.warning(
                f"Unable to reset password - username '{user.username}' ({user.email}) reason=passwords do not match")
            return render_template_string(RESET_PASSWORD_TEMPLATE)

        password_issue = validate_password_strength(password)
        if password_issue:
             flash(password_issue)
             LOGGER.warning(f"Unable to reset password - username '{user.username}' ({user.email}) reason={password_issue}")
             return render_template_string(RESET_PASSWORD_TEMPLATE)

        user.set_password(password)
        user.last_password_reset_success = datetime.now(timezone.utc)
        db.session.commit()
        flash('Your password has been reset.')
        LOGGER.info(f"Password reset - username '{user.username}' ({user.email})")
        return redirect('/login')

    return render_template_string(RESET_PASSWORD_TEMPLATE)
