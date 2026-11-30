"""
Integration tests:
  A) Signup + Login working together (both parts of Module 1)
  B) Module 1 (login) + Module 2 (admin courses)

Every test has the same 2 steps:
    1. DO something   (open a page or send a form)
    2. CHECK the result with assert
"""
import database


# =====================================================================
# A) Signup + Login together
# (signup and login are tested alone in test_signup.py and test_login.py;
#  here we check that they work TOGETHER)
# =====================================================================

def test_signup_then_login_works(client):
    # 1. Do: sign up a new student, then log in with the same details
    client.post(
        "/signup",
        data={
            "name": "Flow Student",
            "email": "flow@test.com",
            "password": "Secret@123",
            "confirm_password": "Secret@123",
        },
    )
    response = client.post(
        "/login",
        data={"email": "flow@test.com", "password": "Secret@123"},
        follow_redirects=True,
    )

    # 2. Check: login works and the dashboard shows the new student
    assert b"Dashboard: Flow Student (student)" in response.data


def test_signup_email_in_capitals_can_login_in_small_letters(client):
    # 1. Do: sign up with a MIXED-case email, then log in with small letters
    client.post(
        "/signup",
        data={
            "name": "Flow Two",
            "email": "Flow2@Test.com",
            "password": "Secret@123",
            "confirm_password": "Secret@123",
        },
    )
    response = client.post(
        "/login",
        data={"email": "flow2@test.com", "password": "Secret@123"},
        follow_redirects=True,
    )

    # 2. Check: login works (signup and login treat the email the same way)
    assert b"Dashboard: Flow Two (student)" in response.data


def test_failed_signup_means_login_is_not_possible(client):
    # 1. Do: signup fails (passwords do not match), then try to log in
    client.post(
        "/signup",
        data={
            "name": "Flow Three",
            "email": "flow3@test.com",
            "password": "Secret@123",
            "confirm_password": "different123",
        },
    )
    response = client.post(
        "/login",
        data={"email": "flow3@test.com", "password": "Secret@123"},
        follow_redirects=True,
    )

    # 2. Check: no account was created, so login is rejected
    assert b"Invalid email or password" in response.data


# =====================================================================
# B) Module 1 (login) + Module 2 (admin courses)
# =====================================================================

# ---------- Not logged in ----------

def test_logged_out_user_is_sent_to_login(client):
    # 1. Do: open an admin page without logging in
    response = client.get("/admin/courses")

    # 2. Check: we are redirected (302) to the login page
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


# ---------- Admin ----------

def test_admin_logs_in_and_opens_course_list(client):
    # 1. Do: log in as admin, then open the admin course list
    client.post(
        "/login", data={"email": "admin@test.com", "password": "admin123"})
    response = client.get("/admin/courses")

    # 2. Check: the page opens (200) and shows "Courses"
    assert response.status_code == 200
    assert b"Courses" in response.data


def test_admin_adds_course_and_it_is_listed(admin_client):
    # 1. Do: admin submits the Add Course form, then opens the list
    admin_client.post(
        "/admin/courses/add",
        data={
            "course_code": "cs101",
            "course_name": "Intro to Programming",
            "department_id": "1",
            "level": "BS",
            "fee": "25000",
            "capacity": "40",
        },
        follow_redirects=True,
    )
    response = admin_client.get("/admin/courses")

    # 2. Check: the course appears in the list and exactly 1 course is saved
    assert b"CS101" in response.data

    conn = database.get_db()
    total = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    conn.close()
    assert total == 1


# ---------- Student ----------

def test_student_is_blocked_from_admin_course_list(student_client):
    # 1. Do: a student opens the admin page
    response = student_client.get("/admin/courses")

    # 2. Check: access is denied (403)
    assert response.status_code == 403
    assert b"Access denied" in response.data


def test_student_cannot_add_a_course_by_posting(student_client):
    # 1. Do: a student sends the Add Course form directly
    response = student_client.post(
        "/admin/courses/add",
        data={
            "course_code": "cs101",
            "course_name": "Intro to Programming",
            "department_id": "1",
            "level": "BS",
            "fee": "25000",
            "capacity": "40",
        },
    )

    # 2. Check: denied (403) and nothing was saved (0 courses)
    assert response.status_code == 403

    conn = database.get_db()
    total = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    conn.close()
    assert total == 0


# ---------- Logout ----------

def test_logout_removes_admin_access(admin_client):
    # 1. Do: admin logs out, then tries the admin page again
    admin_client.get("/logout", follow_redirects=True)
    response = admin_client.get("/admin/courses")

    # 2. Check: sent back to the login page (302)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


# ---------- Full journey ----------

def test_new_student_full_journey(client):
    # 1. Do (Module 1): sign up, then log in
    client.post(
        "/signup",
        data={
            "name": "New Student",
            "email": "journey@test.com",
            "password": "Secret@123",
            "confirm_password": "Secret@123",
        },
    )
    response = client.post(
        "/login",
        data={"email": "journey@test.com", "password": "Secret@123"},
        follow_redirects=True,
    )

    # 2. Check: the dashboard shows the new student
    assert b"Dashboard: New Student (student)" in response.data

    # 3. Do (Module 2): the same student opens an admin page
    response = client.get("/admin/courses")

    # 4. Check: access is denied (403)
    assert response.status_code == 403
