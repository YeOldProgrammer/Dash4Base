import dash
from dash import html, dcc, callback, Output, Input
from flask_login import current_user

dash.register_page(__name__)

def layout():
    if not current_user.is_authenticated:
        return html.Div("Please login to access this page.")

    return html.Div([
        html.H1('This is our Analytics page'),
        html.Div([
            "Select a city: ",
            dcc.RadioItems(
                options=['New York City', 'Montreal', 'San Francisco'],
                value='Montreal',
                id='analytics-input'
            )
        ]),
        html.Br(),
        html.Div(id='analytics-output'),
    ])


@callback(
    Output('analytics-output', 'children'),
    Input('analytics-input', 'value')
)
def update_city_selected(input_value):
    return f'You selected: {input_value}'
