"""
Module 3 (Student: course catalog and enrollment) tests.

Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert
"""
import sqlite3

import database


def add_course(code, name, department_id=1, capacity=30, is_active=1):
    """Put one course straight into the test database."""
    conn = sqlite3.connect(database.DB_NAME)
    conn.execute(
        "INSERT INTO courses (course_code, course_name, department_id, level, fee, capacity, is_active) "
        "VALUES (?, ?, ?, 'BS', 5000, ?, ?)",
        (code, name, department_id, capacity, is_active),
    )
    conn.commit()
    conn.close()

def test_catalog_opens_for_student(student_client):
    # 1. Do: a student opens the course catalog
    response = student_client.get("/student/courses")

    # 2. Check: the page opens (200)
    assert response.status_code == 200
    assert b"Course Catalog" in response.data


def test_admin_cannot_open_student_catalog(admin_client):
    # 1. Do: an admin opens the student catalog
    response = admin_client.get("/student/courses")

    # 2. Check: access denied (403)
    assert response.status_code == 403


def test_logged_out_user_is_sent_to_login(client):
    # 1. Do: open the catalog without logging in
    response = client.get("/student/courses")

    # 2. Check: sent to the login page (302)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_catalog_shows_active_course(student_client):
    add_course("CS101", "Programming Basics")

    response = student_client.get("/student/courses")

    assert b"CS101" in response.data


def test_catalog_hides_inactive_course(student_client):
    add_course("CS999", "Closed Course", is_active=0)

    response = student_client.get("/student/courses")

    assert b"CS999" not in response.data


def test_catalog_shows_seats_left(student_client):
    add_course("CS101", "Programming Basics", capacity=30)
    conn = sqlite3.connect(database.DB_NAME)
    student_id = conn.execute("SELECT id FROM users WHERE email = 'student@test.com'").fetchone()[0]
    course_id = conn.execute("SELECT id FROM courses WHERE course_code = 'CS101'").fetchone()[0]
    # 2 active enrollments and 1 dropped one (dropped must NOT take a seat)
    for status in ("active", "active", "dropped"):
        conn.execute(
            "INSERT INTO enrollments (student_id, course_id, status) VALUES (?, ?, ?)",
            (student_id, course_id, status),
        )
    conn.commit()
    conn.close()

    response = student_client.get("/student/courses")

    assert b"28 seats left" in response.data


def test_catalog_filters_by_department(student_client):
    add_course("CS101", "Programming Basics", department_id=1)
    add_course("BA101", "Business Basics", department_id=2)

    response = student_client.get("/student/courses?department_id=1")

    assert b"CS101" in response.data
    assert b"BA101" not in response.data