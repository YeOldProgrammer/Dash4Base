import dash
from dash import html, dcc, Output, Input, State, dash_table, ALL
import dash_bootstrap_components as dbc
from flask_login import current_user
from utils.db_models import User, AccessLog
from utils.extensions import db
from utils.email_utils import send_password_reset_email
from utils.config import settings
from dash_helper import dash_helper_register
from datetime import datetime
import uuid
import logging

LOGGER = logging.getLogger('app_admin')

dash.register_page(__name__)

DASH_USER_TABLE_CONTAINER = 'user-table-container'
DASH_INTERVAL_COMPONENT = 'interval-component'
DASH_ACCESS_LOG_TABLE_CONTAINER = 'access-log-table-container'
DASH_ACTION_MODAL = 'action-modal'
DASH_MODAL_BODY = 'modal-body'
DASH_MODAL_STORE_DATA = 'modal-store-data'
DASH_RESET_PWD_BTN = 'reset-pwd-btn'
DASH_DELETE_BTN = 'delete-btn'
DASH_ROLE_ITEM = 'role-item'
DASH_MODAL_CANCEL = 'modal-cancel'
DASH_MODAL_CONFIRM = 'modal-confirm'
DASH_ACTION_TRIGGER = 'action-trigger'
DASH_ACTION_OUTPUT = 'action-output'


def layout():
    if not current_user or not current_user.is_authenticated:
        return html.Div([
            html.Div("Please login to access this page."),
            html.Div(id=DASH_USER_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            html.Div(id=DASH_ACCESS_LOG_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            dcc.Interval(id=DASH_INTERVAL_COMPONENT, max_intervals=0, interval=0, n_intervals=0),  # Do not refresh
            html.Div(id=DASH_ACTION_OUTPUT, style={'display': 'none'}),  # hidden for compatibility
            dcc.Store(id=DASH_ACTION_TRIGGER),  # hidden for compatibility
            dcc.Store(id=DASH_MODAL_STORE_DATA),  # hidden for compatibility
            dbc.ModalBody(id=DASH_MODAL_BODY, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_MODAL_CANCEL, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_MODAL_CONFIRM, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_ACTION_MODAL, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_RESET_PWD_BTN, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_DELETE_BTN, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_ROLE_ITEM, style={'display': 'none'}),  # hidden for compatibility
        ])

    if current_user.role != 'admin':
        return html.Div([
            html.Div("Access Denied: Admins only."),
            html.Div(id=DASH_USER_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            html.Div(id=DASH_ACCESS_LOG_TABLE_CONTAINER, style={'display': 'none'}),  # hidden for compatibility
            dcc.Interval(id=DASH_INTERVAL_COMPONENT, max_intervals=0, interval=0, n_intervals=0),  # Do not refresh
            html.Div(id=DASH_ACTION_OUTPUT, style={'display': 'none'}),  # hidden for compatibility
            dcc.Store(id=DASH_ACTION_TRIGGER),  # hidden for compatibility
            dcc.Store(id=DASH_MODAL_STORE_DATA),  # hidden for compatibility
            dbc.ModalBody(id=DASH_MODAL_BODY, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_MODAL_CANCEL, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_MODAL_CONFIRM, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_ACTION_MODAL, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_RESET_PWD_BTN, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_DELETE_BTN, style={'display': 'none'}),  # hidden for compatibility
            dbc.Button(id=DASH_ROLE_ITEM, style={'display': 'none'}),  # hidden for compatibility
        ])

    return html.Div([
        html.H1("Admin Dashboard"),
        
        html.H3("User Management"),
        html.Div(id=DASH_USER_TABLE_CONTAINER),
        html.Br(),
        
        html.H3("Access Logs"),
        html.Div(id=DASH_ACCESS_LOG_TABLE_CONTAINER),
        
        dcc.Interval(id=DASH_INTERVAL_COMPONENT, interval=60*1000, n_intervals=0), # Refresh every minute
        
        # Modals and hidden divs for actions
        html.Div(id=DASH_ACTION_OUTPUT),
        dcc.Store(id=DASH_ACTION_TRIGGER),
        dcc.Store(id=DASH_MODAL_STORE_DATA),
        
        dbc.Modal(
            [
                dbc.ModalHeader(dbc.ModalTitle("Confirm Action")),
                dbc.ModalBody(id=DASH_MODAL_BODY),
                dbc.ModalFooter([
                    dbc.Button("Cancel", id=DASH_MODAL_CANCEL, className="ms-auto", n_clicks=0),
                    dbc.Button("Confirm", id=DASH_MODAL_CONFIRM, color="danger", n_clicks=0),
                ]),
            ],
            id=DASH_ACTION_MODAL,
            is_open=False,
        ),
    ])

def cb_update_user_table(dh):
    if not current_user.is_authenticated or current_user.role != 'admin':
        return ""
        
    users = User.query.all()
    
    table_header = [
        html.Thead(html.Tr([
            html.Th("ID"),
            html.Th("Username"),
            html.Th("Email"),
            html.Th("Role"),
            html.Th("Confirmed"),
            html.Th("Last Login"),
            html.Th("Actions")
        ]))
    ]
    
    rows = []
    for u in users:
        # Disable delete button if it's the current user
        delete_disabled = (u.id == current_user.id)

        rows.append(html.Tr([
            html.Td(u.id),
            html.Td(u.username),
            html.Td(u.email),
            html.Td(u.role),
            html.Td(str(u.confirmed)),
            html.Td(str(u.last_login) if u.last_login else "Never"),
            html.Td([
                dbc.Button("Reset Pwd", id={'type': DASH_RESET_PWD_BTN, 'index': u.id}, color="warning", size="sm", className="me-1", n_clicks=0),
                dbc.Button("Delete", id={'type': DASH_DELETE_BTN, 'index': u.id}, color="danger", size="sm", className="me-1", n_clicks=0, disabled=delete_disabled),

                dbc.DropdownMenu(
                    label="Role",
                    size="sm",
                    color="info",
                    children=[
                        dbc.DropdownMenuItem("User", id={'type': DASH_ROLE_ITEM, 'index': u.id, 'role': 'user'}, n_clicks=0),
                        dbc.DropdownMenuItem("Admin", id={'type': DASH_ROLE_ITEM, 'index': u.id, 'role': 'admin'}, n_clicks=0),
                    ]
                )
            ])
        ]))

    dh.set(DASH_USER_TABLE_CONTAINER, dbc.Table(table_header + [html.Tbody(rows)], bordered=True, hover=True, responsive=True, striped=True))


def cb_update_access_log_table(dh):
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


# Callback to handle modal opening
def cb_toggle_modal(dh):
    is_open = dh.get(DASH_ACTION_MODAL)
    store_data = dh.get(DASH_MODAL_STORE_DATA)
    trigger_id = dh.trigger_id
    trigger_idx = dh.trigger_idx
    trigger_val = dh.trigger_val
    trigger_role = dh.trigger_role
    trigger_count = dh.trigger_count

    if not trigger_id:
        dh.set(DASH_ACTION_MODAL, is_open)
        return

    if trigger_count != 1:
        dh.set(DASH_ACTION_MODAL, False)
        return

    if trigger_id == DASH_MODAL_CANCEL:
        dh.set(DASH_ACTION_MODAL, False)
        return

    if trigger_id == DASH_MODAL_CONFIRM:
        # The actual action is handled by the execute_action callback listening to modal-confirm
        dh.set(DASH_ACTION_MODAL, False)
        dh.set(DASH_MODAL_STORE_DATA, store_data)
        return

    # Handle button clicks
    if trigger_idx:
        # index = trigger_id['index']
        user = User.query.get(trigger_idx)

        if not user:
            dh.set(DASH_ACTION_MODAL, False)
            dh.set(DASH_MODAL_BODY, "User not found")
            dh.set(DASH_MODAL_STORE_DATA, None)
            LOGGER.info(f"Unknown action type: {trigger_id['type']}")
            return

        if trigger_id == DASH_RESET_PWD_BTN:
            dh.set(DASH_ACTION_MODAL, True)
            dh.set(DASH_MODAL_BODY, f"Are you sure you want to send a password reset email to '{user.username}'?")
            dh.set(DASH_MODAL_STORE_DATA, {'action': 'reset_pwd', 'user_id': trigger_idx})
            return

        elif trigger_id == DASH_DELETE_BTN:
            dh.set(DASH_ACTION_MODAL, True)
            dh.set(DASH_MODAL_BODY, f"Are you sure you want to DELETE user '{user.username}'? This cannot be undone.")
            dh.set(DASH_MODAL_STORE_DATA, {'action': 'delete', 'user_id': trigger_idx})
            return

        elif trigger_id == DASH_ROLE_ITEM:
            new_role = trigger_role
            dh.set(DASH_ACTION_MODAL, True)
            dh.set(DASH_MODAL_BODY, f"Are you sure you want to change {user.username}'s role to '{new_role}'?")
            dh.set(DASH_MODAL_STORE_DATA, {'action': 'change_role', 'user_id': trigger_idx, 'new_role': new_role})
            return

        else:
            LOGGER.info(f"Unknown action type: {trigger_id['type']}")

    else:
        LOGGER.info(f"Unknown trigger format")

    dh.set(DASH_ACTION_MODAL, is_open)
    # dh.set(DASH_MODAL_BODY, dash.no_update)
    # dh.set(DASH_MODAL_STORE_DATA, dash.no_update)
    return


# Callback to execute action
def cb_execute_action(dh):
    # n_clicks = dh.get(DASH_MODAL_CONFIRM)
    data = dh.get(DASH_MODAL_STORE_DATA)

    if not data:
        # dh.set(DASH_ACTION_TRIGGER, dash.no_update)
        dh.set(DASH_ACTION_OUTPUT, "")
        return

    user_id = data.get('user_id')
    action = data.get('action')

    user = User.query.get(user_id)

    if not user:
        # dh.set(DASH_ACTION_TRIGGER, dash.no_update)
        dh.set(DASH_ACTION_OUTPUT, dbc.Alert("User not found", color="danger", duration=4000))
        dh.set(DASH_ACTION_MODAL, False, 'is_open')
        return

    try:
        if action == 'reset_pwd':
            # Invalidate old tokens by rotating security token
            user.security_token = str(uuid.uuid4())
            db.session.commit()

            if send_password_reset_email(user):
                dh.set(DASH_ACTION_TRIGGER, {'timestamp': datetime.now().isoformat()})
                dh.set(DASH_ACTION_OUTPUT, dbc.Alert(f"Password reset email sent to {user.email}", color="success", duration=4000))
                dh.set(DASH_ACTION_MODAL, False, 'is_open')
                return
            else:
                # dh.set(DASH_ACTION_TRIGGER, dash.no_update)
                dh.set(DASH_ACTION_OUTPUT, dbc.Alert("Failed to send email", color="danger", duration=4000))
                dh.set(DASH_ACTION_MODAL, False, 'is_open')
                return

        elif action == 'delete':
            if user.id == current_user.id:
                # dh.set(DASH_ACTION_TRIGGER, dash.no_update)
                dh.set(dbc.Alert("You cannot delete yourself!", color="danger", duration=4000))
                dh.set(DASH_ACTION_MODAL, False, 'is_open')
                return

            db.session.delete(user)
            db.session.commit()
            dh.set(DASH_ACTION_TRIGGER, {'timestamp': datetime.now().isoformat()})
            dh.set(DASH_ACTION_OUTPUT, dbc.Alert(f"User '{user.username}' deleted", color="success", duration=4000))
            dh.set(DASH_ACTION_MODAL, False, 'is_open')
            return

        elif action == 'change_role':
            new_role = data.get('new_role')
            user.role = new_role
            db.session.commit()
            dh.set(DASH_ACTION_TRIGGER, {'timestamp': datetime.now().isoformat()})
            dh.set(DASH_ACTION_OUTPUT, dbc.Alert(f"User '{user.username}' role changed to {new_role}", color="success", duration=4000))
            dh.set(DASH_ACTION_MODAL, False, 'is_open')
            return

    except Exception as e:
        # dh.set(DASH_ACTION_TRIGGER, dash.no_update)
        dh.set(DASH_ACTION_OUTPUT, dbc.Alert(f"Error: {str(e)}", color="danger", duration=4000))
        LOGGER.error(f"Failed to execute action '{action}' - {e}")
        return

    # dh.set(DASH_ACTION_TRIGGER, dash.no_update)
    dh.set(DASH_ACTION_OUTPUT, "")
    return


dash_helper_register(Output(DASH_USER_TABLE_CONTAINER, 'children'),
                     Input(DASH_INTERVAL_COMPONENT, 'n_intervals', allow_optional=True),
                     debug=settings.DASH_CALLBACK_DEBUG_REGISTER,
                     log_on_exit=settings.DASH_CALLBACK_DEBUG_EXECUTE,
                     func=cb_update_user_table,
                     layout=layout
                     )

dash_helper_register(Output(DASH_ACCESS_LOG_TABLE_CONTAINER, 'children'),
                     Input(DASH_INTERVAL_COMPONENT, 'n_intervals', allow_optional=True),
                     debug=settings.DASH_CALLBACK_DEBUG_REGISTER,
                     log_on_exit=settings.DASH_CALLBACK_DEBUG_EXECUTE,
                     func=cb_update_access_log_table,
                     layout=layout
                     )


dash_helper_register(Output(DASH_ACTION_MODAL, "is_open"),
                     Output(DASH_MODAL_BODY, "children"),
                     Output(DASH_MODAL_STORE_DATA, "data"),
                     Input({'type': DASH_RESET_PWD_BTN, 'index': ALL}, 'n_clicks'),
                     Input({'type': DASH_DELETE_BTN, 'index': ALL}, 'n_clicks'),
                     Input({'type': DASH_ROLE_ITEM, 'index': ALL, 'role': ALL}, 'n_clicks'),
                     Input(DASH_MODAL_CANCEL, "n_clicks"),
                     Input(DASH_MODAL_CONFIRM, "n_clicks"),
                     State(DASH_ACTION_MODAL, "is_open"),
                     State(DASH_MODAL_STORE_DATA, "data"),
                     debug=settings.DASH_CALLBACK_DEBUG_REGISTER,
                     log_on_exit=settings.DASH_CALLBACK_DEBUG_EXECUTE,
                     func=cb_toggle_modal,
                     layout=layout
                     )

dash_helper_register(Output(DASH_ACTION_TRIGGER, 'data'),
                     Output(DASH_ACTION_OUTPUT, 'children'),
                     Output(DASH_ACTION_MODAL, "is_open", allow_duplicate=True),
                     Input(DASH_MODAL_CONFIRM, 'n_clicks'),
                     State(DASH_MODAL_STORE_DATA, 'data'),
                     debug=settings.DASH_CALLBACK_DEBUG_REGISTER,
                     log_on_exit=settings.DASH_CALLBACK_DEBUG_EXECUTE,
                     func=cb_execute_action,
                     layout=layout,
                     prevent_initial_call=True
                     )
