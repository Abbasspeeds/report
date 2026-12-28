from getpass import getpass

from app import app
from extensions import db
from models.user import User


with app.app_context():

    username = input("Username: ")

    admin = User.query.filter_by(
        username=username,
        role="admin"
    ).first()

    if admin is None:
        print("Admin not found!")

    else:
        password = getpass("New password: ")
        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match!")

        elif len(password) < 12:
            print("Password must have at least 12 characters!")

        else:
            admin.set_password(password)
            db.session.commit()

            print("Password changed successfully!")