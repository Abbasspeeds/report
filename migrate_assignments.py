
import sqlite3
import os
import shutil
from datetime import datetime


DB_PATH = "instance/edureport.db"


def migrate():

    if not os.path.exists(DB_PATH):
        print("Database not found!")
        return

    # Backup
    backup_path = (
        "instance/edureport_backup_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".db"
    )

    shutil.copy2(DB_PATH, backup_path)

    print("Backup created:", backup_path)

    conn = sqlite3.connect(DB_PATH)

    try:

        conn.execute("PRAGMA foreign_keys = OFF")

        conn.execute("BEGIN IMMEDIATE")

        # بررسی اطلاعات قبلی
        rows = conn.execute("""
            SELECT id, teacher_id, subject_id, classroom_id
            FROM teacher_assignment
        """).fetchall()

        # بررسی خالی نبودن classroom_id
        if any(row[3] is None for row in rows):
            raise Exception(
                "Some assignments have empty classroom_id"
            )

        # بررسی وجود کلاس‌ها
        for row in rows:

            classroom = conn.execute("""
                SELECT id FROM classroom
                WHERE id = ?
            """, (row[3],)).fetchone()

            if classroom is None:
                raise Exception(
                    f"Classroom not found for assignment {row[0]}"
                )

        # ساخت جدول جدید
        conn.execute("""
            CREATE TABLE teacher_assignment_new (

                id INTEGER PRIMARY KEY,

                teacher_id INTEGER NOT NULL,

                subject_id INTEGER NOT NULL,

                classroom_id INTEGER NOT NULL,

                FOREIGN KEY (teacher_id)
                    REFERENCES teacher(id),

                FOREIGN KEY (subject_id)
                    REFERENCES subject(id),

                FOREIGN KEY (classroom_id)
                    REFERENCES classroom(id),

                UNIQUE (
                    teacher_id,
                    subject_id,
                    classroom_id
                )
            )
        """)

        # انتقال اطلاعات قبلی
        conn.executemany("""
            INSERT INTO teacher_assignment_new
            (id, teacher_id, subject_id, classroom_id)
            VALUES (?, ?, ?, ?)
        """, rows)

        # بررسی کلیدهای خارجی جدول جدید
        violations = conn.execute("""
            PRAGMA foreign_key_check(teacher_assignment_new)
        """).fetchall()

        if violations:
            raise Exception(
                f"Foreign key errors: {violations}"
            )

        # جایگزینی جدول قدیمی
        conn.execute("""
            DROP TABLE teacher_assignment
        """)

        conn.execute("""
            ALTER TABLE teacher_assignment_new
            RENAME TO teacher_assignment
        """)

        conn.commit()

        conn.execute("PRAGMA foreign_keys = ON")

        print("\nMigration completed successfully!")

        print("\nPreserved assignments:")

        result = conn.execute("""
            SELECT
                ta.id,
                t.id,
                s.id,
                c.name
            FROM teacher_assignment ta
            JOIN teacher t ON t.id = ta.teacher_id
            JOIN subject s ON s.id = ta.subject_id
            JOIN classroom c ON c.id = ta.classroom_id
            ORDER BY ta.id
        """).fetchall()

        for row in result:
            print(row)

        print("\nNew table structure:")

        columns = conn.execute("""
            PRAGMA table_info(teacher_assignment)
        """).fetchall()

        for column in columns:
            print(column)

        print("\nForeign keys:")

        foreign_keys = conn.execute("""
            PRAGMA foreign_key_list(teacher_assignment)
        """).fetchall()

        for key in foreign_keys:
            print(key)

    except Exception as e:

        conn.rollback()

        print("\nMigration failed!")
        print(e)
        print("Original database was not committed with changes.")
        print("Backup:", backup_path)

    finally:

        conn.close()


if __name__ == "__main__":
    migrate()
