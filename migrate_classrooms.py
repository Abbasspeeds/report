
import os
import shutil
import sqlite3

from app import app
from extensions import db
from sqlalchemy import text


DB_PATH = r"C:\Users\Abbas\Desktop\EduReport\instance\edureport.db"

# 1. Backup
backup_path = DB_PATH.replace(".db", "_backup.db")
shutil.copy2(DB_PATH, backup_path)

print("Backup created:", backup_path)


with app.app_context():

    with db.engine.begin() as connection:

        # 2. Read old student data
        students = connection.execute(
            text("SELECT classroom, grade FROM student")
        ).fetchall()

        # 3. Create classrooms
        classroom_grades = {}

        for classroom_name, grade in students:

            if classroom_name:
                classroom_grades[classroom_name] = grade

        for name, grade in classroom_grades.items():

            exists = connection.execute(
                text("""
                    SELECT id FROM classroom
                    WHERE name = :name
                """),
                {"name": name}
            ).fetchone()

            if not exists:
                connection.execute(
                    text("""
                        INSERT INTO classroom (name, grade, capacity)
                        VALUES (:name, :grade, 30)
                    """),
                    {"name": name, "grade": grade}
                )

        # 4. Add new columns if needed
        student_columns = [
            row[1] for row in connection.execute(
                text("PRAGMA table_info(student)")
            ).fetchall()
        ]

        assignment_columns = [
            row[1] for row in connection.execute(
                text("PRAGMA table_info(teacher_assignment)")
            ).fetchall()
        ]

        if "classroom_id" not in student_columns:
            connection.execute(
                text("ALTER TABLE student ADD COLUMN classroom_id INTEGER")
            )

        if "classroom_id" not in assignment_columns:
            connection.execute(
                text("ALTER TABLE teacher_assignment ADD COLUMN classroom_id INTEGER")
            )

        # 5. Map students to classrooms
        connection.execute(
            text("""
                UPDATE student
                SET classroom_id = (
                    SELECT classroom.id
                    FROM classroom
                    WHERE classroom.name = student.classroom
                )
            """)
        )

        # 6. Map teacher assignments
        connection.execute(
            text("""
                UPDATE teacher_assignment
                SET classroom_id = (
                    SELECT classroom.id
                    FROM classroom
                    WHERE classroom.name = teacher_assignment.classroom
                )
            """)
        )

        # 7. Check migration
        students_result = connection.execute(
            text("""
                SELECT id, first_name, last_name, classroom, classroom_id
                FROM student
            """)
        ).fetchall()

        assignments_result = connection.execute(
            text("""
                SELECT id, teacher_id, subject_id, classroom, classroom_id
                FROM teacher_assignment
            """)
        ).fetchall()

        print("\nStudents:")
        for row in students_result:
            print(row)

        print("\nTeacher assignments:")
        for row in assignments_result:
            print(row)

        # Stop if any row was not mapped
        missing_students = connection.execute(
            text("""
                SELECT COUNT(*) FROM student
                WHERE classroom_id IS NULL
            """)
        ).scalar()

        missing_assignments = connection.execute(
            text("""
                SELECT COUNT(*) FROM teacher_assignment
                WHERE classroom_id IS NULL
            """)
        ).scalar()

        if missing_students or missing_assignments:
            raise Exception("Some classroom records were not mapped!")

print("\nMigration completed successfully!")
