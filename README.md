# Dash 4.0 Flask Application

This project is a Dash 4.0 application integrated with Flask, featuring user authentication, role-based access control, email confirmation, and a modular Dash page structure.

## Features

- **Dash 4.0**: Utilizes modern Dash advancements.
- **Modular Structure**: Uses Dash Pages for a multi-page application structure.
- **Configuration**: Environment variable-based configuration using `python-dotenv` and `pydantic`.
- **Database**: SQLAlchemy ORM with support for SQLite (default) and PostgreSQL. Alembic for migrations.
- **Web Server**: Configurable web server (Flask debug or Cheroot).
- **Logging**: Comprehensive logging with rotation and JSON/text formatting options.
- **Authentication**: User login/logout with Flask-Login.
- **Access Control**: Role-based access control (RBAC) and email confirmation.

## Setup

1.  **Clone the repository.**
2.  **Create a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```
3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
4.  **Configure Environment Variables:**
    - Create a file `instance/config.env`.
    - Add the necessary environment variables (see `utils/config.py` for required variables).
    - Example `instance/config.env`:
      ```
      SECRET_KEY=supersecretkey
      DATABASE_URL=sqlite:///instance/app_db.sqlite
      WEB_SERVER_TYPE=flask
      HOST_IP=0.0.0.0
      HOST_PORT=8080
      LOG_LEVEL=DEBUG
      LOG_FORMAT=text
      LOG_ROLLOVER_HOUR=0
      LOG_BACKUP_COUNT=7
      ```
5.  **Run the application:**
    ```bash
    python app.py
    ```

## CLI Commands

The application includes several CLI commands to manage users and roles. Run these commands using `flask` or `python app.py`.

### Create a User
Creates a new user with the specified details.
```bash
flask create-user <username> <email> <password> <role>
# Example:
flask create-user admin admin@example.com securepass123 admin
```

### Reset Password
Resets the password for an existing user.
```bash
flask reset-password <username> <new_password>
# Example:
flask reset-password admin newsecurepass456
```

### Change User Role
Changes the role of an existing user.
```bash
flask change-role <username> <new_role>
# Example:
flask change-role admin user
```

### List Users
Lists all registered users with their ID, username, email, role, and confirmation status.
```bash
flask list-users
```

## Project Structure

- `/dash_pages`: Dash pages for the application.
- `/instance`: Instance-specific data (config, logs, sqlite db).
- `/utils`: Utility modules for configuration, database logic, and logging.
- `app.py`: Main application entry point.
