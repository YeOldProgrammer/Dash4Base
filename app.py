import os
import dash
from dash import Dash, html, dcc
import dash_bootstrap_components as dbc
from flask import Flask, request, redirect, url_for, flash, render_template_string, render_template
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message
from utils.config import settings
from utils.app_logging import setup_logging
from utils.db_logic import init_db
from utils.db_models import User, AccessLog
from utils.extensions import db, login_manager, mail
from utils.email_utils import send_confirmation_email, send_password_reset_email, send_account_attempt_email
import logging
from datetime import datetime, timedelta, timezone
import click

# Initialize logging
setup_logging()

# Initialize Flask app
server = Flask(__name__)
server.config['SECRET_KEY'] = settings.SECRET_KEY
server.config['SQLALCHEMY_DATABASE_URI'] = settings.DATABASE_URL
server.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Mail Configuration
server.config['MAIL_SERVER'] = settings.MAIL_SERVER
server.config['MAIL_PORT'] = settings.MAIL_PORT
server.config['MAIL_USERNAME'] = settings.MAIL_USERNAME
server.config['MAIL_PASSWORD'] = settings.MAIL_PASSWORD
server.config['MAIL_USE_TLS'] = settings.MAIL_USE_TLS
server.config['MAIL_USE_SSL'] = settings.MAIL_USE_SSL
server.config['MAIL_DEFAULT_SENDER'] = settings.MAIL_DEFAULT_SENDER

mail.init_app(server)

# Initialize Database
init_db(server)

# Initialize Login Manager
login_manager.init_app(server)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)

# Initialize Dash app
app = Dash(__name__,
           server=server,
           use_pages=True,
           pages_folder='dash_pages',
           external_stylesheets=[dbc.themes.BOOTSTRAP],
           suppress_callback_exceptions=settings.DASH_SUPPRESS_CALLBACK_EXCEPTIONS)

def get_navbar():
    links = []
    page_links = []
    for page in dash.page_registry.values():
        page_links.append(dbc.DropdownMenuItem(dbc.NavLink(page['name'], href=page["relative_path"])))

    if current_user.is_authenticated:
        links.append(dbc.DropdownMenu(
            children=page_links,
            nav=True,
            in_navbar=True,
            label='Pages',
        ))

        links.append(dbc.DropdownMenu(
            children=[
                dbc.DropdownMenuItem("Profile", href="/profile"),
                dbc.DropdownMenuItem("Admin", href="/admin") if current_user.role == 'admin' else None,
                dbc.DropdownMenuItem(divider=True),
                dbc.DropdownMenuItem("Logout", href="/logout", external_link=True),
            ],
            nav=True,
            in_navbar=True,
            label=current_user.username,
        ))
    else:
        links.append(dbc.NavItem(dbc.NavLink("Login", href="/login", external_link=True)))
        links.append(dbc.NavItem(dbc.NavLink("Register", href="/register", external_link=True)))

    return dbc.NavbarSimple(
        children=links,
        brand="Dash 4.0 App",
        brand_href="/",
        color="primary",
        dark=True,
    )

app.layout = html.Div([
    dcc.Location(id='url', refresh=False), # To trigger callbacks on URL change if needed
    html.Div(id='navbar-container'),
    dbc.Container(dash.page_container, className="mt-4")
])

# Callback to update navbar based on login status
@app.callback(
    dash.Output('navbar-container', 'children'),
    [dash.Input('url', 'pathname')]
)
def update_navbar(pathname):
    return get_navbar()

# Request Logging
@server.before_request
def log_request_info():
    if request.path.startswith('/assets') or request.path.startswith('/_dash') or \
            request.path.startswith('/_favicon.ico') or request.path.startswith('/favicon.ico') or \
            request.path.startswith('/_reload-hash'):
        return
    user = current_user.username if current_user.is_authenticated else 'anonymous'

    logging.debug(f"Page access: {request.method} {request.path}", extra={'user': user})

# Flask Routes for Authentication
@server.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = 'unknown user'
        username = 'unknown username'
        try:
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')

            # Check if email exists
            existing_user_email = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()

            if existing_user_email:
                # Send email that account is being attempted to be used
                send_account_attempt_email(email)
                flash('Registration successful. Please check your email for confirmation.', 'success') # Don't reveal user exists
                return redirect('/login')

            if db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none():
                flash('Username already exists')
                return redirect('/register')

            # Password strength check (basic)
            if len(password) < 8:
                 flash('Password must be at least 8 characters long.')
                 return redirect('/register')

            user = User(username=username, email=email)
            user.set_password(password)
            user.create_request_sent = True
            db.session.add(user)
            db.session.commit()

            # Send confirmation email
            if send_confirmation_email(user):
                flash('A confirmation email has been sent via email.', 'success')
            else:
                flash('Registration successful but failed to send confirmation email.', 'warning')

            return redirect('/login')

        except Exception as exception_obj:
            flash('Registration failed', 'warning')
            logging.error(f"Register failed user='{username}' error={exception_obj}",
                          extra={'user': user, 'username': username}, exc_info=True)

    return render_template_string('''
        {% extends "base_auth.html" %}
        {% block content %}
        <h2>Register</h2>
        <form method="post">
            <div class="mb-3">
                <label for="username" class="form-label">Username</label>
                <input type="text" class="form-control" id="username" name="username" required>
            </div>
            <div class="mb-3">
                <label for="email" class="form-label">Email</label>
                <input type="email" class="form-control" id="email" name="email" required>
            </div>
            <div class="mb-3">
                <label for="password" class="form-label">Password</label>
                <input type="password" class="form-control" id="password" name="password" required>
            </div>
            <button type="submit" class="btn btn-primary">Register</button>
        </form>
        <p class="mt-3">Already have an account? <a href="/login">Login</a></p>
        {% endblock %}
    ''')

@server.route('/login', methods=['GET', 'POST'])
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
                    return render_template_string('''
                        {% extends "base_auth.html" %}
                        {% block content %}
                        <h2>Login</h2>
                        <form method="post">
                            <div class="mb-3">
                                <label for="username" class="form-label">Username</label>
                                <input type="text" class="form-control" id="username" name="username" required value="{{ request.form.username }}">
                            </div>
                            <div class="mb-3">
                                <label for="password" class="form-label">Password</label>
                                <input type="password" class="form-control" id="password" name="password" required>
                            </div>
                            <button type="submit" class="btn btn-primary">Login</button>
                        </form>
                        <p class="mt-3">Don't have an account? <a href="/register">Register</a></p>
                        <p>Forgot Password? <a href="/reset_password_request">Reset Password</a></p>
                        {% endblock %}
                    ''', request=request)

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

    return render_template_string('''
        {% extends "base_auth.html" %}
        {% block content %}
        <h2>Login</h2>
        <form method="post">
            <div class="mb-3">
                <label for="username" class="form-label">Username</label>
                <input type="text" class="form-control" id="username" name="username" required>
            </div>
            <div class="mb-3">
                <label for="password" class="form-label">Password</label>
                <input type="password" class="form-control" id="password" name="password" required>
            </div>
            <button type="submit" class="btn btn-primary">Login</button>
        </form>
        <p class="mt-3">Don't have an account? <a href="/register">Register</a></p>
        <p>Forgot Password? <a href="/reset_password_request">Reset Password</a></p>
        {% endblock %}
    ''')

@server.route('/logout')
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

@server.route('/confirm/<token>')
def confirm_email(token):
    try:
        user = User.verify_confirmation_token(token)
        if not user:
            flash('The confirmation link is invalid or has expired.', 'danger')
            return redirect('/') # Redirect to home or login if invalid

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

@server.route('/reset_password_request', methods=['GET', 'POST'])
def reset_password_request():
    if current_user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        user = 'unknown user'
        try:
            email = request.form.get('email')
            user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
            if user:
                send_password_reset_email(user)
                user.last_password_reset_request = datetime.now(timezone.utc)
                db.session.commit()
            flash('Check your email for the instructions to reset your password')
            return redirect('/login')

        except Exception as exception_obj:
            flash('Password reset failed', 'warning')
            logging.error(f"Password reset failed user='{user}' error={exception_obj}", extra={'user': user},
                          exc_info=True)

    return render_template_string('''
        {% extends "base_auth.html" %}
        {% block content %}
        <h2>Reset Password</h2>
        <form method="post">
            <div class="mb-3">
                <label for="email" class="form-label">Email</label>
                <input type="email" class="form-control" id="email" name="email" required>
            </div>
            <button type="submit" class="btn btn-primary">Request Password Reset</button>
        </form>
        {% endblock %}
    ''')

@server.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect('/')
    user = User.verify_reset_password_token(token)
    if not user:
        return redirect('/')
    if request.method == 'POST':
        password = request.form.get('password')
        if len(password) < 8:
             flash('Password must be at least 8 characters long.')
             return redirect(url_for('reset_password', token=token))
             
        user.set_password(password)
        user.last_password_reset_success = datetime.now(timezone.utc)
        db.session.commit()
        flash('Your password has been reset.')
        return redirect('/login')
    return render_template_string('''
        {% extends "base_auth.html" %}
        {% block content %}
        <h2>Reset Password</h2>
        <form method="post">
            <div class="mb-3">
                <label for="password" class="form-label">New Password</label>
                <input type="password" class="form-control" id="password" name="password" required>
            </div>
            <button type="submit" class="btn btn-primary">Reset Password</button>
        </form>
        {% endblock %}
    ''')

# CLI Commands
@server.cli.command("create-user")
@click.argument("username")
@click.argument("email")
@click.argument("password")
@click.argument("role")
def create_user(username, email, password, role):
    try:
        if db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none():
            print("Username already exists")
            return
        if db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none():
            print("Email already exists")
            return

        user = User(username=username, email=email, role=role, confirmed=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print(f"User {username} created successfully")

    except Exception as exception_obj:
        print(f"User {username} failed to be created - {exception_obj}")
        logging.error(f"User {username} failed to be created - {exception_obj}",
                      extra={'username': username, 'role': role}, exc_info=True)

@server.cli.command("reset-password")
@click.argument("username")
@click.argument("password")
def reset_user_password(username, password):
    try:
        user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
        if not user:
            print("User not found")
            return
        user.set_password(password)
        db.session.commit()
        print(f"Password for {username} reset successfully")

    except Exception as exception_obj:
        print(f"Password for {username} reset failed - {exception_obj}")
        logging.error(f"User {username} failed to have password reset - {exception_obj}",
                      extra={'username': username}, exc_info=True)

@server.cli.command("change-role")
@click.argument("username")
@click.argument("role")
def change_user_role(username, role):
    try:
        user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
        if not user:
            print("User not found")
            return
        user.role = role
        db.session.commit()
        print(f"Role for {username} changed to {role}")

    except Exception as exception_obj:
        print(f"Role for {username} failed to change to {role}")
        logging.error(f"User {username} failed to have role changed to '{role}' - {exception_obj}",
                      extra={'username': username, 'role': role}, exc_info=True)


if __name__ == '__main__':
    if settings.WEB_SERVER_TYPE == 'cheroot':
        from cheroot.wsgi import Server as CherootServer
        from cheroot.wsgi import PathInfoDispatcher
        
        d = PathInfoDispatcher({'/': server})
        server = CherootServer((settings.HOST_IP, settings.HOST_PORT), d)

        try:
            server.start()
        except KeyboardInterrupt:
            server.stop()
    else:
        # app.run(host=settings.HOST_IP, port=settings.HOST_PORT, debug=True)
        app.run(port=settings.HOST_PORT, debug=True)
