from app import app
from extensions import db
from models.user import User


with app.app_context():

    username = input("Admin username: ")
    password = input("Admin password: ")

    admin = User(
        username=username,
        role="admin"
    )

    admin.set_password(password)

    db.session.add(admin)
    db.session.commit()

    print("Admin created successfully!")