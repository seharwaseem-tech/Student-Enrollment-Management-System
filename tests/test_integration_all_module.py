# ---------- End-to-End tests: Modules 1, 2, 3 and 4 together ----------

"""End-to-end integration tests across Modules 1, 2, 3, and 4."""
import database


def login(client, email, password):
    """Log in through the real login page (Module 1)."""
    client.post("/login", data={"email": email, "password": password})


def login_admin(client):
    """Log in as the test admin."""
    login(client, "admin@test.com", "admin123")


def login_student(client):
    """Log in as the test student."""
    login(client, "student@test.com", "student123")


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


def last_enrollment_id(code):
    """Return the id of the newest enrollment of a course."""
    conn = database.get_db()
    row = conn.execute(
        "SELECT id FROM enrollments WHERE course_id = ? ORDER BY id DESC", (course_id(code),)
    ).fetchone()
    conn.close()
    return row["id"]


def sections(response):
    """Split the history page into (current part, dropped part)."""
    current_part, dropped_part = response.data.decode().split("Dropped Courses")
    return current_part, dropped_part


def login(client, email, password):
    """Log in through the real login page (Module 1)."""
    client.post("/login", data={"email": email, "password": password})


def login_admin(client):
    """Log in as the test admin."""
    login(client, "admin@test.com", "admin123")


def login_student(client):
    """Log in as the test student."""
    login(client, "student@test.com", "student123")


def last_enrollment_id(code):
    """Return the id of the newest enrollment of a course."""
    conn = database.get_db()
    row = conn.execute(
        "SELECT id FROM enrollments WHERE course_id = ? ORDER BY id DESC", (course_id(code),)
    ).fetchone()
    conn.close()
    return row["id"]


def test_full_story_across_all_modules(client):
    # Module 1 + 2: admin logs in and creates a course
    login_admin(client)
    client.post("/admin/courses/add", data={
        "course_code": "CS101", "course_name": "Programming Basics",
        "department_id": 1, "level": "BS", "fee": "5000", "capacity": "30",
    })
    client.get("/logout")

    # Module 1 + 3: student logs in and enrolls -> Module 4: current course
    login_student(client)
    client.post(f"/student/enroll/{course_id('CS101')}")
    current_part, dropped_part = sections(client.get("/student/history"))
    assert "CS101" in current_part
    assert "CS101" not in dropped_part

    # Module 3: student drops it -> Module 4: dropped course
    client.post(f"/student/drop/{last_enrollment_id('CS101')}")
    current_part, dropped_part = sections(client.get("/student/history"))
    assert "CS101" not in current_part
    assert "CS101" in dropped_part
    client.get("/logout")

    # Module 2: admin removes the course (soft delete)
    login_admin(client)
    client.post(f"/admin/courses/{course_id('CS101')}/delete")
    client.get("/logout")

    # Module 4: record is kept and marked as removed
    login_student(client)
    _, dropped_part = sections(client.get("/student/history"))
    assert "CS101" in dropped_part
    assert "Course removed by admin" in dropped_part


def test_enroll_drop_enroll_again_shows_both_records(client):
    add_course("CS101")
    login_student(client)

    client.post(f"/student/enroll/{course_id('CS101')}")
    client.post(f"/student/drop/{last_enrollment_id('CS101')}")
    client.post(f"/student/enroll/{course_id('CS101')}")
    current_part, dropped_part = sections(client.get("/student/history"))

    assert current_part.count("CS101") == 1
    assert dropped_part.count("CS101") == 1
