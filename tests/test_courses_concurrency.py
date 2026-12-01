"""Admin lowers a course capacity while a student enrolls at the same moment."""
import sqlite3
import threading
import time

from werkzeug.security import generate_password_hash

import database
from app import app as flask_app
from modules.course_module import courses as courses_module


class SlowConnection(sqlite3.Connection):  # pylint: disable=too-few-public-methods
    """A connection that pauses after every SELECT, to make the tiny gap visible."""

    def execute(self, sql, *args):
        """Run SQL and pause briefly after SELECT queries."""
        result = super().execute(sql, *args)
        if sql.lstrip().upper().startswith("SELECT"):
            time.sleep(0.3)
        return result


def slow_get_db():
    """Same as database.get_db(), but slow."""
    conn = sqlite3.connect(database.DB_NAME, factory=SlowConnection)
    conn.row_factory = sqlite3.Row
    return conn


def test_capacity_edit_and_enroll_at_the_same_time_stay_consistent(admin_client, monkeypatch):
    """Ensure concurrent capacity edit and enrollment keep active count within capacity."""
    # A course with 10 seats and 8 active enrollments, plus a second student
    conn = database.get_db()
    conn.execute(
        "INSERT INTO courses (course_code, course_name, department_id, level, fee, capacity) "
        "VALUES ('CS101', 'Programming Basics', 1, 'BS', 5000, 10)"
    )
    conn.execute(
        "INSERT INTO users (name, email, password, role) "
        "VALUES ('Second', 'second@test.com', ?, 'student')",
        (generate_password_hash("Second@123"),),
    )
    conn.commit()
    course_id = conn.execute(
        "SELECT id FROM courses WHERE course_code = 'CS101'"
    ).fetchone()["id"]
    for _ in range(8):
        conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (2, ?)", (course_id,))
    conn.commit()
    conn.close()

    monkeypatch.setattr(courses_module, "get_db", slow_get_db)

    student = flask_app.test_client()
    student.post("/login", data={"email": "second@test.com", "password": "Second@123"})

    def admin_lowers_capacity():
        admin_client.post(
            f"/admin/courses/{course_id}/edit", data={"fee": "5000", "capacity": "8"}
        )

    def student_enrolls():
        time.sleep(0.1)
        student.post(f"/student/enroll/{course_id}")

    threads = [
        threading.Thread(target=admin_lowers_capacity),
        threading.Thread(target=student_enrolls),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    conn = database.get_db()
    capacity = conn.execute(
        "SELECT capacity FROM courses WHERE id = ?", (course_id,)
    ).fetchone()["capacity"]
    enrolled = conn.execute(
        "SELECT COUNT(*) AS n FROM enrollments WHERE course_id = ? AND status = 'active'",
        (course_id,),
    ).fetchone()["n"]
    conn.close()

    assert enrolled <= capacity
