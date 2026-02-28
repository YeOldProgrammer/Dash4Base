import dash
from dash import html, dcc, callback, Output, Input, State
import dash_bootstrap_components as dbc
from flask_login import current_user
from utils.extensions import db
from dash_helper import dash_helper_register
from utils.config import settings

dash.register_page(__name__)

DASH_UPDATE_OUTPUT = 'update-output'
DASH_UPDATE_INPUT = 'update-btn'
DASH_UPDATE_EMAIL = 'update-email'


def layout():
    if not current_user or not current_user.is_authenticated:
        return html.Div([
            html.Div("Please login to access this page."),
            dbc.Input(id=DASH_UPDATE_EMAIL, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_UPDATE_INPUT, style={'display': 'none'}),  # hidden for compatibility
            html.Div(id=DASH_UPDATE_OUTPUT, style={'display': 'none'})  # hidden for compatibility
            ])

    return html.Div([
        html.H1("User Profile"),
        html.P(f"Username: {current_user.username}"),
        html.P(f"Email: {current_user.email}"),
        html.P(f"Role: {current_user.role}"),
        html.P(f"Confirmed: {current_user.confirmed}"),
        
        html.Hr(),
        html.H3("Update Information"),
        dbc.Input(id=DASH_UPDATE_EMAIL, placeholder='New Email', type='email', value=current_user.email),
        html.Br(),
        dbc.Button("Update Email", id=DASH_UPDATE_INPUT, color="primary"),
        html.Div(id=DASH_UPDATE_OUTPUT)
    ])


def cb_update_profile(dh):
    n_clicks = dh.get(DASH_UPDATE_INPUT)
    new_email = dh.get(DASH_UPDATE_EMAIL)

    if n_clicks is None or not new_email:
        return ""
    
    if not current_user.is_authenticated:
        return "Not authenticated"

    try:
        current_user.email = new_email
        db.session.commit()
        dh.set(DASH_UPDATE_OUTPUT, "Email updated successfully")

    except Exception as e:
        dh.set(DASH_UPDATE_OUTPUT, f"Error updating email: {e}")


dash_helper_register(Output(DASH_UPDATE_OUTPUT, 'children'),
                     Input(DASH_UPDATE_INPUT, 'n_clicks'),
                     State(DASH_UPDATE_EMAIL, 'value'),
                     debug=settings.DASH_CALLBACK_DEBUG_REGISTER,
                     log_on_exit=settings.DASH_CALLBACK_DEBUG_EXECUTE,
                     func=cb_update_profile,
                     layout=layout
                     )
