from flask import url_for, flash
from flask_mail import Message
from .extensions import mail
from .db_models import User
import logging

def send_confirmation_email(user):
    token = user.get_confirmation_token()
    confirm_url = url_for('confirm_email', token=token, _external=True)
    html_content = f'<p>Please click the link to confirm your email: <a href="{confirm_url}">{confirm_url}</a></p>'
    msg = Message('Confirm Your Email', recipients=[user.email], html=html_content)
    try:
        mail.send(msg)
        return True
    except Exception as e:
        logging.error(f"Failed to send confirmation email: {e}")
        return False

def send_password_reset_email(user):
    token = user.get_reset_password_token()
    reset_url = url_for('reset_password', token=token, _external=True)
    html_content = f'<p>To reset your password, click the following link: <a href="{reset_url}">{reset_url}</a></p>'
    msg = Message('Password Reset Request', recipients=[user.email], html=html_content)
    try:
        mail.send(msg)
        return True
    except Exception as e:
        logging.error(f"Failed to send password reset email: {e}")
        return False

def send_account_attempt_email(email):
    # Send an email that the account is being attempted to be used and a link to reset the password if this is valid.
    # This is for when someone tries to register with an existing email.
    
    # We need to find the user to generate a token, but we don't want to expose if the user exists or not in the UI response.
    # However, internally we know the email exists.
    user = User.query.filter_by(email=email).first()
    if user:
        token = user.get_reset_password_token()
        reset_url = url_for('reset_password', token=token, _external=True)
        html_content = f'<p>Someone attempted to register with your email address. If this was you, you can reset your password here: <a href="{reset_url}">{reset_url}</a></p>'
        msg = Message('Account Registration Attempt', recipients=[email], html=html_content)
        try:
            mail.send(msg)
            return True
        except Exception as e:
            logging.error(f"Failed to send account attempt email: {e}")
            return False
    return False
