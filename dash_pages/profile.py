import dash
from dash import html, dcc, callback, Output, Input, State
import dash_bootstrap_components as dbc
from flask_login import current_user
from utils.db_models import User
from utils.extensions import db

dash.register_page(__name__)

def layout():
    if not current_user.is_authenticated:
        return html.Div("Please login to access this page.")

    return html.Div([
        html.H1("User Profile"),
        html.P(f"Username: {current_user.username}"),
        html.P(f"Email: {current_user.email}"),
        html.P(f"Role: {current_user.role}"),
        html.P(f"Confirmed: {current_user.confirmed}"),
        
        html.Hr(),
        html.H3("Update Information"),
        dbc.Input(id='update-email', placeholder='New Email', type='email', value=current_user.email),
        html.Br(),
        dbc.Button("Update Email", id='update-btn', color="primary"),
        html.Div(id='update-output')
    ])

@callback(
    Output('update-output', 'children'),
    Input('update-btn', 'n_clicks'),
    State('update-email', 'value')
)
def update_profile(n_clicks, new_email):
    if n_clicks is None or not new_email:
        return ""
    
    if not current_user.is_authenticated:
        return "Not authenticated"

    try:
        current_user.email = new_email
        db.session.commit()
        return "Email updated successfully"
    except Exception as e:
        return f"Error updating email: {e}"
