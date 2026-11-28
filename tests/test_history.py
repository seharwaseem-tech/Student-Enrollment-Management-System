"""
Module 4 (Student Enrollment History) tests:
1. Unit tests - get_student_history() function on its own
2. Integration tests - /student/history page (route + template + database)
"""
import database
from modules.history_module.history import get_student_history


# ---------- small helpers ----------
def user_id(email):
    """Return the id of a user from the test database."""
    conn = database.get_db()
    row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row["id"]


def add_other_student():
    """Add a second student and return the id."""
    conn = database.get_db()
    conn.execute(
        "INSERT INTO users (name, email, password, role) "
        "VALUES ('Other', 'other@test.com', 'not-used', 'student')"
    )
    conn.commit()
    conn.close()
    return user_id("other@test.com")


def add_course(code, name="Test Course", is_active=1):
    """Put one course straight into the test database."""
    conn = database.get_db()
    conn.execute(
        "INSERT INTO courses (course_code, course_name, department_id, level, fee, capacity, "
        "is_active) VALUES (?, ?, 1, 'BS', 5000, 30, ?)",
        (code, name, is_active),
    )
    conn.commit()
    conn.close()


def course_id(code):
    """Return the id of a course."""
    conn = database.get_db()
    row = conn.execute("SELECT id FROM courses WHERE course_code = ?", (code,)).fetchone()
    conn.close()
    return row["id"]


def enroll(student, code, status="active", enrolled_at=None):
    """Insert one enrollment row directly (enrolled_at is optional)."""
    conn = database.get_db()
    conn.execute(
        "INSERT INTO enrollments (student_id, course_id, status, enrolled_at) "
        "VALUES (?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP))",
        (student, course_id(code), status, enrolled_at),
    )
    conn.commit()
    conn.close()


def history_for(student):
    """Call the function under test with a fresh connection."""
    conn = database.get_db()
    result = get_student_history(conn, student)
    conn.close()
    return result


def codes(records):
    """Return only the course codes of a list of records."""
    return [record["course_code"] for record in records]


def sections(response):
    """Split the history page into (current part, dropped part)."""
    current_part, dropped_part = response.data.decode().split("Dropped Courses")
    return current_part, dropped_part


# =====================================================================
# 1. UNIT TESTS: get_student_history()
# =====================================================================
def test_history_is_empty_for_a_new_student(client):
    current, dropped = history_for(user_id("student@test.com"))

    assert current == []
    assert dropped == []


def test_history_splits_current_and_dropped(client):
    student = user_id("student@test.com")
    add_course("CS101")
    add_course("CS201")
    enroll(student, "CS101", "active")
    enroll(student, "CS201", "dropped")

    current, dropped = history_for(student)

    assert codes(current) == ["CS101"]
    assert codes(dropped) == ["CS201"]


def test_history_does_not_include_other_students(client):
    student = user_id("student@test.com")
    other = add_other_student()
    add_course("CS101")
    enroll(other, "CS101")

    current, dropped = history_for(student)

    assert current == []
    assert dropped == []


def test_history_keeps_courses_removed_by_admin(client):
    student = user_id("student@test.com")
    add_course("CS101")
    add_course("OLD1", is_active=0)
    enroll(student, "CS101")
    enroll(student, "OLD1")

    current, _ = history_for(student)
    flags = {record["course_code"]: record["removed_by_admin"] for record in current}

    assert flags == {"CS101": False, "OLD1": True}


def test_history_is_sorted_newest_first(client):
    student = user_id("student@test.com")
    add_course("CS101")
    add_course("CS201")
    enroll(student, "CS101", enrolled_at="2026-01-01 10:00:00")
    enroll(student, "CS201", enrolled_at="2026-02-01 10:00:00")

    current, _ = history_for(student)

    assert codes(current) == ["CS201", "CS101"]


def test_dropped_then_enrolled_again_gives_one_record_in_each_list(client):
    student = user_id("student@test.com")
    add_course("CS101")
    enroll(student, "CS101", "dropped", enrolled_at="2026-01-01 10:00:00")
    enroll(student, "CS101", "active", enrolled_at="2026-02-01 10:00:00")

    current, dropped = history_for(student)

    assert codes(current) == ["CS101"]
    assert codes(dropped) == ["CS101"]


# =====================================================================
# 2. INTEGRATION TESTS: the /student/history page
# =====================================================================
def test_logged_out_user_is_sent_to_login(client):
    response = client.get("/student/history")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_cannot_open_student_history(admin_client):
    response = admin_client.get("/student/history")

    assert response.status_code == 403


def test_empty_history_shows_a_message(student_client):
    response = student_client.get("/student/history")

    assert response.status_code == 200
    assert b"no enrollment history yet" in response.data


def test_page_shows_current_and_dropped_in_separate_sections(student_client):
    student = user_id("student@test.com")
    add_course("CS101")
    add_course("CS201")
    enroll(student, "CS101", "active")
    enroll(student, "CS201", "dropped")

    current_part, dropped_part = sections(student_client.get("/student/history"))

    assert "CS101" in current_part
    assert "CS201" not in current_part
    assert "CS201" in dropped_part
    assert "CS101" not in dropped_part


def test_page_notes_a_course_removed_by_admin(student_client):
    student = user_id("student@test.com")
    add_course("OLD1", is_active=0)
    enroll(student, "OLD1", "dropped")

    response = student_client.get("/student/history")

    assert b"OLD1" in response.data
    assert b"Course removed by admin" in response.data


def test_page_does_not_show_another_students_courses(student_client):
    other = add_other_student()
    add_course("CS999")
    enroll(other, "CS999")

    response = student_client.get("/student/history")

    assert b"CS999" not in response.data


def test_student_navbar_has_a_history_link(student_client):
    response = student_client.get("/student/courses")

    assert b"/student/history" in response.data
