import dash
from dash import html
from flask_login import current_user

dash.register_page(__name__, user_index=True)

def layout():
    if not current_user.is_authenticated:
        return html.Div("Please login to access this page.")

    return html.Div([
        html.H1('This is our Archive page'),
        html.Div('This is our Archive page content.'),
    ])
