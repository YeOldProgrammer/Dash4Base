import dash
from dash import html, dcc, Output, Input
from flask_login import current_user
from dash_helper import dash_helper_register
from utils.config import settings

dash.register_page(__name__, user_index=True)

DASH_ANALYTICS_INPUT = 'analytics-input'
DASH_ANALYTICS_OUTPUT = 'analytics-output'


def layout():
    if not current_user or not current_user.is_authenticated:
        return html.Div([
                html.Div("Please login to access this page."),
                dcc.RadioItems(id=DASH_ANALYTICS_INPUT, style={'display': 'none'}),  # hidden for compatibility
                html.Div(id=DASH_ANALYTICS_OUTPUT, style={'display': 'none'}),  # hidden for compatibility
            ])

    return html.Div([
        html.H1('This is our Analytics page'),
        html.Div([
            "Select a city: ",
            dcc.RadioItems(
                options=['New York City', 'Montreal', 'San Francisco'],
                value='Montreal',
                id=DASH_ANALYTICS_INPUT
            )
        ]),
        html.Br(),
        html.Div(id=DASH_ANALYTICS_OUTPUT),
    ])


def cb_update_city_selected(dh):
    input_value = dh.get(DASH_ANALYTICS_INPUT)
    dh.set(DASH_ANALYTICS_OUTPUT, f'You selected: {input_value}')


dash_helper_register(Output(DASH_ANALYTICS_OUTPUT, 'children'),
                     Input(DASH_ANALYTICS_INPUT, 'value'),
                     debug=settings.DASH_CALLBACK_DEBUG_REGISTER,
                     log_on_exit=settings.DASH_CALLBACK_DEBUG_EXECUTE,
                     func=cb_update_city_selected,
                     layout=layout
                     )