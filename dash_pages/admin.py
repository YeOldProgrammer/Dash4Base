import dash
from dash import html, dcc, callback, Output, Input, State, dash_table
import dash_bootstrap_components as dbc
from flask_login import current_user
from utils.db_models import User, AccessLog
from utils.extensions import db
import pandas as pd
from utils.config import settings
from dash_helper import dash_helper_register

dash.register_page(__name__)

DASH_USER_TABLE_CONTAINER = 'user-table-container'
DASH_INTERVAL_COMPONENT = 'interval-component'
DASH_ACCESS_LOG_TABLE_CONTAINER = 'access-log-table-container'

def layout():
    if not current_user or not current_user.is_authenticated:
        return html.Div([
            html.Div("Please login to access this page."),
            html.Div(id=DASH_USER_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            html.Div(id=DASH_ACCESS_LOG_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            dcc.Interval(id=DASH_INTERVAL_COMPONENT, max_intervals=0, interval=0, n_intervals=0)  # Do not refresh
        ])

    if current_user.role != 'admin':
        return html.Div([
            html.Div("Access Denied: Admins only."),
            html.Div(id=DASH_USER_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            html.Div(id=DASH_ACCESS_LOG_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            dcc.Interval(id=DASH_INTERVAL_COMPONENT, max_intervals=0, interval=0, n_intervals=0)  # Do not refresh
        ])

    return html.Div([
        html.H1("Admin Dashboard"),
        
        html.H3("User Management"),
        html.Div(id=DASH_USER_TABLE_CONTAINER),
        html.Br(),
        
        html.H3("Access Logs"),
        html.Div(id=DASH_ACCESS_LOG_TABLE_CONTAINER),
        
        dcc.Interval(id=DASH_INTERVAL_COMPONENT, interval=60*1000, n_intervals=0) # Refresh every minute
    ])

def update_user_table(dh):
    if not current_user.is_authenticated or current_user.role != 'admin':
        return ""
        
    users = User.query.all()
    data = []
    for u in users:
        data.append({
            'ID': u.id,
            'Username': u.username,
            'Email': u.email,
            'Role': u.role,
            'Confirmed': u.confirmed,
            'Last Login': u.last_login,
            'Failed Logins': u.last_failed_login
        })

    dh.set(DASH_USER_TABLE_CONTAINER, dash_table.DataTable(
        data=data,
        columns=[{'name': i, 'id': i} for i in ['ID', 'Username', 'Email', 'Role', 'Confirmed', 'Last Login', 'Failed Logins']],
        page_size=10,
        style_table={'overflowX': 'auto'},
    ))


def update_access_log_table(dh):
    if not current_user.is_authenticated or current_user.role != 'admin':
        return ""
        
    logs = AccessLog.query.order_by(AccessLog.timestamp.desc()).limit(100).all()
    data = []
    for l in logs:
        data.append({
            'ID': l.id,
            'User ID': l.user_id,
            'Username': l.username,
            'Action': l.action,
            'IP Address': l.ip_address,
            'Timestamp': l.timestamp,
            'Success': l.success
        })

    dh.set(DASH_ACCESS_LOG_TABLE_CONTAINER, dash_table.DataTable(
        data=data,
        columns=[{'name': i, 'id': i} for i in ['ID', 'User ID', 'Username', 'Action', 'IP Address', 'Timestamp', 'Success']],
        page_size=10,
        style_table={'overflowX': 'auto'},
    ))


dash_helper_register(Output(DASH_USER_TABLE_CONTAINER, 'children'),
                     Input(DASH_INTERVAL_COMPONENT, 'n_intervals', allow_optional=True),
                     callback_name='update_user_table',
                     debug=settings.DASH_CALLBACK_DEBUG,
                     func=update_user_table,
                     layout=layout
                     )

dash_helper_register(Output(DASH_ACCESS_LOG_TABLE_CONTAINER, 'children'),
                     Input(DASH_INTERVAL_COMPONENT, 'n_intervals', allow_optional=True),
                     callback_name='update_access_log_table',
                     debug=settings.DASH_CALLBACK_DEBUG,
                     func=update_access_log_table,
                     layout=layout
                     )
