import dash
from dash import html, dcc, callback, Output, Input, State, dash_table
import dash_bootstrap_components as dbc
from flask_login import current_user
from utils.db_models import User, AccessLog
from utils.extensions import db
import pandas as pd

dash.register_page(__name__)

def layout():
    if not current_user.is_authenticated:
        return html.Div("Please login to access this page.")
    if current_user.role != 'admin':
        return html.Div("Access Denied: Admins only.")

    return html.Div([
        html.H1("Admin Dashboard"),
        
        html.H3("User Management"),
        html.Div(id='user-table-container'),
        html.Br(),
        
        html.H3("Access Logs"),
        html.Div(id='access-log-table-container'),
        
        dcc.Interval(id='interval-component', interval=60*1000, n_intervals=0) # Refresh every minute
    ])

@callback(
    Output('user-table-container', 'children'),
    Input('interval-component', 'n_intervals')
)
def update_user_table(n):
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
    
    return dash_table.DataTable(
        data=data,
        columns=[{'name': i, 'id': i} for i in ['ID', 'Username', 'Email', 'Role', 'Confirmed', 'Last Login', 'Failed Logins']],
        page_size=10,
        style_table={'overflowX': 'auto'},
    )

@callback(
    Output('access-log-table-container', 'children'),
    Input('interval-component', 'n_intervals')
)
def update_access_log_table(n):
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
    
    return dash_table.DataTable(
        data=data,
        columns=[{'name': i, 'id': i} for i in ['ID', 'User ID', 'Username', 'Action', 'IP Address', 'Timestamp', 'Success']],
        page_size=10,
        style_table={'overflowX': 'auto'},
    )
