import dash
from dash import html

dash.register_page(__name__)

layout = html.Div([
    html.Div([
        html.H1("Invalid or expired password reset link"),
        html.Div('Please use the latest link sent or try to reset your password again.'),
        html.Br(),
        html.A("Register", href="/register"),
        html.Br(),
        html.A("Home", href="/")
    ])
])
