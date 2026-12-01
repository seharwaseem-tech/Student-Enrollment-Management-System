"""
Module 3 (Student: course catalog and enrollment) tests.

Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert
"""
import sqlite3
import threading
import time

import pytest
from werkzeug.security import generate_password_hash

import database
from modules.student_module import student as student_module


def add_course(code, name, department_id=1, capacity=30, is_active=1, level="BS"):
    """Put one course straight into the test database."""
    conn = sqlite3.connect(database.DB_NAME)
    conn.execute(
        "INSERT INTO courses (course_code, course_name, department_id, level, fee, capacity, is_active) "
        "VALUES (?, ?, ?, ?, 5000, ?, ?)",
        (code, name, department_id, level, capacity, is_active),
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


def get_student_id():
    conn = sqlite3.connect(database.DB_NAME)
    student_id = conn.execute("SELECT id FROM users WHERE email = 'student@test.com'").fetchone()[0]
    conn.close()
    return student_id


def get_course_id(code):
    conn = sqlite3.connect(database.DB_NAME)
    course_id = conn.execute("SELECT id FROM courses WHERE course_code = ?", (code,)).fetchone()[0]
    conn.close()
    return course_id


def count_active_enrollments(course_id, student_id):
    conn = sqlite3.connect(database.DB_NAME)
    count = conn.execute(
        "SELECT COUNT(*) FROM enrollments WHERE course_id = ? AND student_id = ? AND status = 'active'",
        (course_id, student_id),
    ).fetchone()[0]
    conn.close()
    return count


def test_student_can_enroll(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    response = student_client.post(f"/student/enroll/{course_id}")

    assert response.status_code == 302
    assert count_active_enrollments(course_id, get_student_id()) == 1


def test_student_cannot_enroll_twice(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    student_client.post(f"/student/enroll/{course_id}")
    student_client.post(f"/student/enroll/{course_id}")

    assert count_active_enrollments(course_id, get_student_id()) == 1


def test_student_cannot_enroll_in_full_course(student_client):
    add_course("CS101", "Programming Basics", capacity=1)
    course_id = get_course_id("CS101")
    # another student takes the only seat
    conn = sqlite3.connect(database.DB_NAME)
    conn.execute("INSERT INTO users (name, email, password, role) VALUES ('Other', 'other@test.com', 'x', 'student')")
    other_id = conn.execute("SELECT id FROM users WHERE email = 'other@test.com'").fetchone()[0]
    conn.execute("INSERT INTO enrollments (student_id, course_id, status) VALUES (?, ?, 'active')", (other_id, course_id))
    conn.commit()
    conn.close()

    student_client.post(f"/student/enroll/{course_id}")

    assert count_active_enrollments(course_id, get_student_id()) == 0


def test_student_cannot_enroll_in_inactive_course(student_client):
    add_course("CS999", "Closed Course", is_active=0)
    course_id = get_course_id("CS999")

    student_client.post(f"/student/enroll/{course_id}")

    assert count_active_enrollments(course_id, get_student_id()) == 0


def test_seats_left_goes_down_after_enroll(student_client):
    add_course("CS101", "Programming Basics", capacity=30)
    course_id = get_course_id("CS101")

    student_client.post(f"/student/enroll/{course_id}")
    response = student_client.get("/student/courses")

    assert b"29 seats left" in response.data


def test_enroll_needs_login(client):
    response = client.post("/student/enroll/1")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_cannot_enroll(admin_client):
    response = admin_client.post("/student/enroll/1")

    assert response.status_code == 403


def test_enroll_does_not_work_with_get(student_client):
    response = student_client.get("/student/enroll/1")

    assert response.status_code == 405


def get_enrollment_id(course_id, student_id):
    conn = sqlite3.connect(database.DB_NAME)
    enrollment_id = conn.execute(
        "SELECT id FROM enrollments WHERE course_id = ? AND student_id = ? ORDER BY id DESC",
        (course_id, student_id),
    ).fetchone()[0]
    conn.close()
    return enrollment_id


def get_enrollment_status(enrollment_id):
    conn = sqlite3.connect(database.DB_NAME)
    status = conn.execute("SELECT status FROM enrollments WHERE id = ?", (enrollment_id,)).fetchone()[0]
    conn.close()
    return status


def add_other_student_enrollment(course_id, email):
    """Make another student and enroll him; return his enrollment id."""
    conn = sqlite3.connect(database.DB_NAME)
    conn.execute(
        "INSERT INTO users (name, email, password, role) VALUES ('Other', ?, 'x', 'student')", (email,)
    )
    other_id = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()[0]
    conn.execute("INSERT INTO enrollments (student_id, course_id, status) VALUES (?, ?, 'active')", (other_id, course_id))
    enrollment_id = conn.execute("SELECT id FROM enrollments WHERE student_id = ?", (other_id,)).fetchone()[0]
    conn.commit()
    conn.close()
    return enrollment_id


def test_my_courses_opens_for_student(student_client):
    response = student_client.get("/student/my-courses")

    assert response.status_code == 200
    assert b"My Courses" in response.data


def test_my_courses_shows_enrolled_course(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    student_client.post(f"/student/enroll/{course_id}")

    response = student_client.get("/student/my-courses")

    assert b"CS101" in response.data


def test_my_courses_hides_other_students_courses(student_client):
    add_course("CS202", "Other Student Course")
    add_other_student_enrollment(get_course_id("CS202"), "other1@test.com")

    response = student_client.get("/student/my-courses")

    assert response.status_code == 200
    assert b"CS202" not in response.data


def test_my_courses_needs_login(client):
    response = client.get("/student/my-courses")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_cannot_open_my_courses(admin_client):
    response = admin_client.get("/student/my-courses")

    assert response.status_code == 403


def test_student_can_drop_course(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    student_client.post(f"/student/enroll/{course_id}")
    enrollment_id = get_enrollment_id(course_id, get_student_id())

    response = student_client.post(f"/student/drop/{enrollment_id}")

    assert response.status_code == 302
    assert count_active_enrollments(course_id, get_student_id()) == 0
    # the record is kept (not deleted) so the history stays
    assert get_enrollment_status(enrollment_id) == "dropped"


def test_dropped_course_gives_seat_back(student_client):
    add_course("CS101", "Programming Basics", capacity=30)
    course_id = get_course_id("CS101")
    student_client.post(f"/student/enroll/{course_id}")
    enrollment_id = get_enrollment_id(course_id, get_student_id())
    student_client.post(f"/student/drop/{enrollment_id}")

    response = student_client.get("/student/courses")

    assert b"30 seats left" in response.data


def test_student_can_enroll_again_after_drop(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    student_client.post(f"/student/enroll/{course_id}")
    enrollment_id = get_enrollment_id(course_id, get_student_id())
    student_client.post(f"/student/drop/{enrollment_id}")

    student_client.post(f"/student/enroll/{course_id}")

    assert count_active_enrollments(course_id, get_student_id()) == 1


def test_student_cannot_drop_other_students_enrollment(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    other_enrollment_id = add_other_student_enrollment(course_id, "other2@test.com")

    response = student_client.post(f"/student/drop/{other_enrollment_id}")

    assert response.status_code == 302
    assert get_enrollment_status(other_enrollment_id) == "active"


def test_drop_does_not_work_with_get(student_client):
    response = student_client.get("/student/drop/1")

    assert response.status_code == 405


def test_drop_confirmation_page_shows_course(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    student_client.post(f"/student/enroll/{course_id}")
    enrollment_id = get_enrollment_id(course_id, get_student_id())

    response = student_client.get(f"/student/drop/{enrollment_id}/confirm")

    assert response.status_code == 200
    assert b"Are you sure" in response.data
    assert b"CS101" in response.data


def test_cannot_open_confirmation_for_other_students_enrollment(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    other_enrollment_id = add_other_student_enrollment(course_id, "other3@test.com")

    response = student_client.get(f"/student/drop/{other_enrollment_id}/confirm")

    assert response.status_code == 302


def test_drop_confirmation_needs_login(client):
    response = client.get("/student/drop/1/confirm")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_enroll_confirmation_page_shows_course(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    response = student_client.get(f"/student/enroll/{course_id}/confirm")

    assert response.status_code == 200
    assert b"Are you sure" in response.data
    assert b"CS101" in response.data


def test_enroll_confirmation_page_does_not_enroll(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")

    response = student_client.get(f"/student/enroll/{course_id}/confirm")

    # only asking the question: nothing is saved yet
    assert response.status_code == 200
    assert count_active_enrollments(course_id, get_student_id()) == 0


def test_enroll_confirmation_needs_login(client):
    response = client.get("/student/enroll/1/confirm")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_cannot_open_enroll_confirmation(admin_client):
    response = admin_client.get("/student/enroll/1/confirm")

    assert response.status_code == 403


def test_enroll_confirmation_refused_for_inactive_course(student_client):
    add_course("CS999", "Closed Course", is_active=0)
    course_id = get_course_id("CS999")

    response = student_client.get(f"/student/enroll/{course_id}/confirm")

    assert response.status_code == 302


def test_enroll_confirmation_refused_when_already_enrolled(student_client):
    add_course("CS101", "Programming Basics")
    course_id = get_course_id("CS101")
    student_client.post(f"/student/enroll/{course_id}")

    response = student_client.get(f"/student/enroll/{course_id}/confirm")

    assert response.status_code == 302


def test_enroll_confirmation_refused_when_course_is_full(student_client):
    add_course("CS101", "Programming Basics", capacity=1)
    course_id = get_course_id("CS101")
    add_other_student_enrollment(course_id, "other4@test.com")

    response = student_client.get(f"/student/enroll/{course_id}/confirm")

    assert response.status_code == 302


def test_catalog_has_level_dropdown(student_client):
    response = student_client.get("/student/courses")
    assert b'name="level"' in response.data


def test_catalog_level_filter_shows_only_that_level(student_client):
    add_course("BS101", "Bachelor Course", level="BS")
    add_course("MS101", "Master Course", level="MS")
    response = student_client.get("/student/courses?level=MS")
    assert response.status_code == 200
    assert b"Master Course" in response.data
    assert b"Bachelor Course" not in response.data


def test_catalog_shows_all_levels_without_filter(student_client):
    add_course("BS101", "Bachelor Course", level="BS")
    add_course("MS101", "Master Course", level="MS")
    response = student_client.get("/student/courses")
    assert b"Bachelor Course" in response.data
    assert b"Master Course" in response.data


def test_catalog_unknown_level_is_ignored(student_client):
    add_course("BS101", "Bachelor Course", level="BS")
    add_course("MS101", "Master Course", level="MS")
    response = student_client.get("/student/courses?level=XYZ")
    assert response.status_code == 200
    assert b"Bachelor Course" in response.data
    assert b"Master Course" in response.data


def test_catalog_department_and_level_filters_work_together(student_client):
    add_course("BS201", "CS Bachelor", department_id=1, level="BS")
    add_course("BS202", "Other Dept Bachelor", department_id=2, level="BS")
    add_course("MS201", "CS Master", department_id=1, level="MS")
    response = student_client.get("/student/courses?department_id=1&level=BS")
    assert b"CS Bachelor" in response.data
    assert b"Other Dept Bachelor" not in response.data
    assert b"CS Master" not in response.data


def broken_connection():
    """Pretend the database is not available."""
    raise sqlite3.OperationalError("database is locked")


def test_catalog_shows_error_when_database_fails(student_client, monkeypatch):
    monkeypatch.setattr(student_module, "get_connection", broken_connection)

    response = student_client.get("/student/courses")

    assert response.status_code == 200
    assert b"Something went wrong" in response.data


def test_my_courses_shows_error_when_database_fails(student_client, monkeypatch):
    monkeypatch.setattr(student_module, "get_connection", broken_connection)

    response = student_client.get("/student/my-courses")

    assert response.status_code == 200
    assert b"Something went wrong" in response.data


@pytest.mark.parametrize(
    "method, url",
    [
        ("get", "/student/enroll/1/confirm"),
        ("post", "/student/enroll/1"),
        ("get", "/student/drop/1/confirm"),
        ("post", "/student/drop/1"),
    ],
)
def test_enroll_and_drop_do_not_crash_when_database_fails(
    student_client, monkeypatch, method, url
):
    monkeypatch.setattr(student_module, "get_connection", broken_connection)

    response = getattr(student_client, method)(url)

    # a friendly redirect, not a 500 error page
    assert response.status_code == 302


def test_enroll_in_missing_course_shows_message(student_client):
    response = student_client.post("/student/enroll/99999", follow_redirects=True)

    assert response.status_code == 200
    assert b"This course is not available" in response.data


def test_enroll_with_zero_id_shows_message(student_client):
    response = student_client.post("/student/enroll/0", follow_redirects=True)

    assert b"This course is not available" in response.data


def test_enroll_with_text_id_gives_404(student_client):
    response = student_client.post("/student/enroll/abc")

    assert response.status_code == 404


def test_drop_missing_enrollment_shows_message(student_client):
    response = student_client.post("/student/drop/99999", follow_redirects=True)

    assert b"Enrollment not found" in response.data


def test_catalog_ignores_text_department_id(student_client):
    add_course("CS101", "Programming Basics")

    response = student_client.get("/student/courses?department_id=abc")

    assert response.status_code == 200
    assert b"CS101" in response.data


def test_two_students_cannot_take_the_last_seat_together(client, monkeypatch):
    # a course with only 1 seat
    conn = sqlite3.connect(database.DB_NAME)
    conn.execute("INSERT INTO courses (course_code, course_name, department_id, level, fee, capacity, is_active) VALUES ('CS101','Basics',1,'BS',5000,1,1)")
    course_id = conn.execute("SELECT id FROM courses WHERE course_code='CS101'").fetchone()[0]
    conn.execute("INSERT INTO users (name,email,password,role) VALUES ('Two','two@test.com',?, 'student')", (generate_password_hash("Student@123"),))
    conn.commit()
    conn.close()

    # make the rule check slow, so both requests are inside it at the same time
    original = student_module.check_enrollment_rules

    def slow_check(conn, student_id, course):
        result = original(conn, student_id, course)
        time.sleep(0.3)
        return result

    monkeypatch.setattr(student_module, "check_enrollment_rules", slow_check)

    app = client.application
    clients = []
    for email, pw in (("student@test.com", "student123"), ("two@test.com", "Student@123")):
        c = app.test_client()
        c.post("/login", data={"email": email, "password": pw})
        clients.append(c)

    threads = [threading.Thread(target=c.post, args=(f"/student/enroll/{course_id}",)) for c in clients]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    conn = sqlite3.connect(database.DB_NAME)
    count = conn.execute("SELECT COUNT(*) FROM enrollments WHERE course_id=? AND status='active'", (course_id,)).fetchone()[0]
    conn.close()
    assert count == 1
