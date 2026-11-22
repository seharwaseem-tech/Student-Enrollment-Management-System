"""
Integration tests for Module 3 (student enrollment) working with
Module 1 (login) and Module 2 (admin course management).

Each test follows a real story: one user does something, then
another user (or the same one) checks the result.
"""
import sqlite3

import database


# ---------- small helpers ----------
def login(client, email, password):
    client.post("/login", data={"email": email, "password": password})


def login_admin(client):
    login(client, "admin@test.com", "admin123")


def login_student(client):
    login(client, "student@test.com", "student123")


def add_course(code, name, capacity=30):
    conn = sqlite3.connect(database.DB_NAME)
    conn.execute(
        "INSERT INTO courses (course_code, course_name, department_id, level, fee, capacity, is_active) "
        "VALUES (?, ?, 1, 'BS', 5000, ?, 1)",
        (code, name, capacity),
    )
    conn.commit()
    conn.close()


def get_course_id(code):
    conn = sqlite3.connect(database.DB_NAME)
    course_id = conn.execute("SELECT id FROM courses WHERE course_code = ?", (code,)).fetchone()[0]
    conn.close()
    return course_id


def get_enrollment_id(course_id):
    conn = sqlite3.connect(database.DB_NAME)
    enrollment_id = conn.execute(
        "SELECT id FROM enrollments WHERE course_id = ? ORDER BY id DESC", (course_id,)
    ).fetchone()[0]
    conn.close()
    return enrollment_id


def count_active(course_id):
    conn = sqlite3.connect(database.DB_NAME)
    count = conn.execute(
        "SELECT COUNT(*) FROM enrollments WHERE course_id = ? AND status = 'active'", (course_id,)
    ).fetchone()[0]
    conn.close()
    return count


# ---------- Module 1 + Module 3 ----------
def test_login_then_enroll_flow(client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    # 1. Not logged in: the catalog is closed
    assert client.get("/student/courses").status_code == 302

    # 2. Student logs in (Module 1), now the catalog opens (Module 3)
    login_student(client)
    assert client.get("/student/courses").status_code == 200

    # 3. Student enrolls and sees the course in My Courses
    client.post(f"/student/enroll/{course_id}")
    response = client.get("/student/my-courses")
    assert b"CS101" in response.data


# ---------- Module 2 + Module 3 ----------
def test_student_enrollment_shows_in_admin_count(client):
    add_course("CS101", "Programming Basics", capacity=30)
    course_id = get_course_id("CS101")

    # Student enrolls (Module 3)
    login_student(client)
    client.post(f"/student/enroll/{course_id}")
    client.get("/logout")

    # Admin opens the course list (Module 2) and sees 1 / 30
    login_admin(client)
    response = client.get("/admin/courses")
    assert b"1 / 30" in response.data


def test_student_drop_updates_admin_count(client):
    add_course("CS101", "Programming Basics", capacity=30)
    course_id = get_course_id("CS101")

    # Student enrolls, then drops (Module 3)
    login_student(client)
    client.post(f"/student/enroll/{course_id}")
    client.post(f"/student/drop/{get_enrollment_id(course_id)}")
    client.get("/logout")

    # Admin sees 0 / 30 again (Module 2)
    login_admin(client)
    response = client.get("/admin/courses")
    assert b"0 / 30" in response.data


def test_admin_removes_course_student_cannot_see_or_enroll(client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    # Admin removes the course (Module 2)
    login_admin(client)
    client.post(f"/admin/courses/{course_id}/delete")
    client.get("/logout")

    # Student cannot see it or enroll in it (Module 3)
    login_student(client)
    response = client.get("/student/courses")
    assert b"CS101" not in response.data

    client.post(f"/student/enroll/{course_id}")
    assert count_active(course_id) == 0


def test_removed_course_stays_in_students_record(client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    # Student enrolls first (Module 3)
    login_student(client)
    client.post(f"/student/enroll/{course_id}")
    client.get("/logout")

    # Then admin removes the course (Module 2)
    login_admin(client)
    client.post(f"/admin/courses/{course_id}/delete")
    client.get("/logout")

    # The student's record is kept ("Existing student records will be kept")
    login_student(client)
    response = client.get("/student/my-courses")
    assert b"CS101" in response.data