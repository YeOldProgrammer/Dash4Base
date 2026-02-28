from flask import url_for, flash
from flask_mail import Message
from .extensions import mail
from .db_models import User
from utils.config import settings
import logging

LOGGER = logging.getLogger('email')
AUTH_BASE = 'auth'

def format_subject(subject):
    if settings.MAIL_SUBJECT_PREFIX:
        mail_subject = settings.MAIL_SUBJECT_PREFIX + ': ' + subject
    else:
        mail_subject = subject
    return mail_subject


def format_message(html_content):
    html_message = f"""
<HTML>
  <BODY>
    {html_content}
    <font size=-2>This email was generated in the '{settings.ENV_NAME}' environment.</font>
  </BODY>
</HTML>
"""

    return html_message


def send_confirmation_email(user):
    token = user.get_confirmation_token()
    confirm_url = url_for(f'{AUTH_BASE}.confirm_email', token=token, _external=True)
    html_content = format_message(f'<p>Please click this <a href="{confirm_url}">link</a> to confirm your email.</p>')
    msg = Message(format_subject('Confirm Your Email'), recipients=[user.email], html=html_content)
    try:
        mail.send(msg)
        LOGGER.info(f"Sent confirmation email to '{user.email}' token='{token}'")
        return True
    except Exception as e:
        LOGGER.error(f"Failed to send confirmation email: {e}")
        return False

def send_password_reset_email(user):
    token = user.get_reset_password_token()
    reset_url = url_for(f'{AUTH_BASE}.reset_password', token=token, _external=True)
    html_content = format_message(f'<p>To reset your password, click this <a href="{reset_url}">link</a>.</p>')
    msg = Message(format_subject('Password Reset Request'), recipients=[user.email], html=html_content)
    try:
        mail.send(msg)
        LOGGER.info(f"Sent password reset email to '{user.email}' token='{token}'")
        return True
    except Exception as e:
        LOGGER.error(f"Failed to send password reset email: {e}")
        return False

def send_account_attempt_email(email):
    # Send an email that the account is being attempted to be used and a link to reset the password if this is valid.
    # This is for when someone tries to register with an existing email.
    
    # We need to find the user to generate a token, but we don't want to expose if the user exists or not in the UI response.
    # However, internally we know the email exists.
    user = User.query.filter_by(email=email).first()
    if user:
        token = user.get_reset_password_token()
        reset_url = url_for(f'{AUTH_BASE}.reset_password', token=token, _external=True)
        html_content = format_message(f'<p>Someone attempted to register with your email address. If this was you, you can reset your password <a href="{reset_url}">here</a>.</p>')
        msg = Message(format_subject('Account Registration Attempt'), recipients=[email], html=html_content)
        try:
            mail.send(msg)
            LOGGER.info(f"Sent account attempt email to '{email}' token='{token}'")
            return True
        except Exception as e:
            LOGGER.error(f"Failed to send account attempt email: {e}")
            return False
    return False
