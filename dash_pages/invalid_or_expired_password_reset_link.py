import dash
from dash import html

dash.register_page(__name__)

layout = html.Div([
    html.Div([
        html.H1("Invalid or expired registration link"),
        html.Div('Please use the latest link sent or try to register again.'),
        html.Br(),
        html.A("Reset", href="/reset_password_request"),
        html.Br(),
        html.A("Home", href="/")
    ])
])
