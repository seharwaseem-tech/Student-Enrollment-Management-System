import database


COURSE_FORM = {
    "course_code": "cs101",
    "course_name": "Intro to Programming",
    "department_id": "1",
    "level": "BS",
    "fee": "25000",
    "capacity": "40",
}


def login(client, email, password):
    """Helper: submit the login form and follow the redirect."""
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def count_courses():
    """Helper: count the course rows in the test database."""
    conn = database.get_db()
    total = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    conn.close()
    return total


# ---------- Module 1 (login) protecting Module 2 (admin courses) ----------

def test_logged_out_user_is_sent_to_login(client):
    response = client.get("/admin/courses")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_admin_logs_in_and_opens_course_list(client):
    login(client, "admin@test.com", "admin123")
    response = client.get("/admin/courses")
    assert response.status_code == 200
    assert b"Courses" in response.data


def test_admin_adds_course_and_it_is_listed(admin_client):
    admin_client.post("/admin/courses/add", data=COURSE_FORM, follow_redirects=True)
    response = admin_client.get("/admin/courses")
    assert b"CS101" in response.data
    assert count_courses() == 1


def test_student_is_blocked_from_admin_course_list(student_client):
    response = student_client.get("/admin/courses")
    assert response.status_code == 403
    assert b"Access denied" in response.data


def test_student_cannot_add_a_course_by_posting(student_client):
    response = student_client.post("/admin/courses/add", data=COURSE_FORM)
    assert response.status_code == 403
    assert count_courses() == 0


def test_logout_removes_admin_access(admin_client):
    admin_client.get("/logout", follow_redirects=True)
    response = admin_client.get("/admin/courses")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_new_student_full_journey(client):
    # Module 1: sign up, log in
    client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "journey@test.com",
            "password": "secret123",
            "confirm_password": "secret123",
        },
    )
    response = login(client, "journey@test.com", "secret123")
    assert b"Dashboard: New Student (student)" in response.data

    # Module 2: the same student must not reach the admin pages
    response = client.get("/admin/courses")
    assert response.status_code == 403