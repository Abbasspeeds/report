
from app import app
from extensions import db
from sqlalchemy import inspect

with app.app_context():

    inspector = inspect(db.engine)

    print("\nDATABASE:", db.engine.url)

    tables = [
        "student",
        "classroom",
        "teacher_assignment",
        "teacher",
        "subject",
        "grade"
    ]

    for table in tables:

        print("\n----------------------")
        print("TABLE:", table)

        if inspector.has_table(table):

            columns = inspector.get_columns(table)

            for column in columns:
                print(column["name"])

        else:
            print("TABLE NOT FOUND")
