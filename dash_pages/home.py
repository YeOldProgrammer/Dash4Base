import dash
from dash import html
from flask_login import current_user

dash.register_page(__name__, path='/', user_index=True)

def layout():
    if current_user.is_authenticated:
        content = [
            html.H1(f'Welcome, {current_user.username}!'),
            html.Div('This is our Home page content.'),
            html.Br(),
            html.A("Go to Profile", href="/profile"),
            html.Br()
        ]
        if current_user.role == 'admin':
            content.append(html.A("Go to Admin Dashboard", href="/admin"))

        return html.Div(content)
    else:
        return html.Div([
            html.H1('Welcome to the Dash App'),
            html.Div('Please login or register to access the application.'),
            html.Br(),
            html.A("Login", href="/login"),
            html.Br(),
            html.A("Register", href="/register")
        ])
