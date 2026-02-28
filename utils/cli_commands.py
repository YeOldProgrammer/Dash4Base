import click
from tabulate import tabulate
from .extensions import db
from .db_models import User
import logging

def register_commands(app):
    @app.cli.command("create-user")
    @click.argument("username")
    @click.argument("email")
    @click.argument("password")
    @click.argument("role")
    def create_user(username, email, password, role):
        try:
            if db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none():
                print("Username already exists")
                return
            if db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none():
                print("Email already exists")
                return

            user = User(username=username, email=email, role=role, confirmed=True)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            print(f"User {username} created successfully")

        except Exception as exception_obj:
            print(f"User {username} failed to be created - {exception_obj}")
            logging.error(f"User {username} failed to be created - {exception_obj}",
                          extra={'username': username, 'role': role}, exc_info=True)

    @app.cli.command("reset-password")
    @click.argument("username")
    @click.argument("password")
    def reset_user_password(username, password):
        try:
            user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
            if not user:
                print("User not found")
                return
            user.set_password(password)
            db.session.commit()
            print(f"Password for {username} reset successfully")

        except Exception as exception_obj:
            print(f"Password for {username} reset failed - {exception_obj}")
            logging.error(f"User {username} failed to have password reset - {exception_obj}",
                          extra={'username': username}, exc_info=True)

    @app.cli.command("change-role")
    @click.argument("username")
    @click.argument("role")
    def change_user_role(username, role):
        try:
            user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
            if not user:
                print("User not found")
                return
            user.role = role
            db.session.commit()
            print(f"Role for {username} changed to {role}")

        except Exception as exception_obj:
            print(f"Role for {username} failed to change to {role}")
            logging.error(f"User {username} failed to have role changed to '{role}' - {exception_obj}",
                          extra={'username': username, 'role': role}, exc_info=True)

    @app.cli.command("delete-user")
    @click.argument("username")
    def delete_user(username):
        try:
            user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
            if not user:
                print("User not found")
                return
            
            db.session.delete(user)
            db.session.commit()
            print(f"User '{username}' deleted successfully")

        except Exception as exception_obj:
            print(f"Failed to delete user {username} - {exception_obj}")
            logging.error(f"Failed to delete user {username} - {exception_obj}",
                          extra={'username': username}, exc_info=True)

    @app.cli.command("list-users")
    def list_users():
        try:
            users = db.session.execute(db.select(User)).scalars().all()
            if not users:
                print("No users found")
                return
            
            data = []
            for user in users:
                data.append([user.id, user.username, user.email, user.role, str(user.confirmed)])
                
            print(tabulate(data, headers=["ID", "Username", "Email", "Role", "Confirmed"], tablefmt="psql"))
                
        except Exception as exception_obj:
            print(f"Failed to list users - {exception_obj}")
            logging.error(f"Failed to list users - {exception_obj}", exc_info=True)
