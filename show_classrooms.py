
from app import app
from extensions import db
from sqlalchemy import text

with app.app_context():

    tables = {
        "classroom": "SELECT * FROM classroom",
        "student": "SELECT * FROM student",
        "teacher_assignment": "SELECT * FROM teacher_assignment"
    }

    for table, query in tables.items():

        print("\n========================")
        print("TABLE:", table)
        print("========================")

        rows = db.session.execute(text(query)).fetchall()

        for row in rows:
            print(row)
