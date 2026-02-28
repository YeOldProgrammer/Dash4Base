import os
import dash
from dash import Dash, html, dcc
import dash_bootstrap_components as dbc
from flask import Flask, request
from flask_login import current_user
from utils.config import settings
from utils.app_logging import setup_logging
from utils.db_logic import init_db
from utils.db_models import User
from utils.extensions import db, login_manager, mail
from utils.cli_commands import register_commands
from utils.auth_routes import auth_bp
import logging

# Initialize logging
setup_logging()

LOGGER = logging.getLogger('app')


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
login_manager.login_view = 'auth.login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)

# Register CLI commands
register_commands(server)

# Register Auth Blueprint
server.register_blueprint(auth_bp)

# Initialize Dash app
app = Dash(__name__,
           server=server,
           use_pages=True,
           pages_folder='dash_pages',
           external_stylesheets=[dbc.themes.BOOTSTRAP],
           suppress_callback_exceptions=settings.DASH_SUPPRESS_CALLBACK_EXCEPTIONS)

def get_navbar():
    top_links = []
    page_links = []
    for page in dash.page_registry.values():
        if page.get('user_index', False) is True:
            page_links.append(dbc.DropdownMenuItem(page['name'], href=page["relative_path"]))

    if current_user.is_authenticated:
        top_links.append(dbc.DropdownMenuItem(divider=True))
        top_links.append(dbc.DropdownMenu(
            children=page_links,
            nav=True,
            in_navbar=True,
            label='Pages',
        ))

        user_links = [
            dbc.DropdownMenuItem("Profile", href="/profile"),
            dbc.DropdownMenuItem("Admin", href="/admin") if current_user.role == 'admin' else None,
            dbc.DropdownMenuItem(divider=True),
            dbc.DropdownMenuItem("Logout", href="/logout", external_link=True),
        ]

        top_links.append(dbc.DropdownMenu(
            children=user_links,
            nav=True,
            in_navbar=True,
            label=current_user.username,
        ))
    else:
        top_links.append(dbc.NavItem(dbc.NavLink("Login", href="/login", external_link=True)))
        top_links.append(dbc.NavItem(dbc.NavLink("Register", href="/register", external_link=True)))

    return dbc.NavbarSimple(
        children=top_links,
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
    if request.path.startswith('/assets') or \
       request.path.startswith('/_dash') or \
       request.path.startswith('/_favicon.ico') or \
       request.path.startswith('/favicon.ico') or \
       request.path.startswith('/_reload-hash'):
        return
    user = current_user.username if current_user.is_authenticated else 'anonymous'

    LOGGER.debug(f"Page access: {request.method} {request.path} user={user}", extra={'user': user})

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
